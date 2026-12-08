"""Permission decisions for the data-access plane.

WorkbenchBridge does not replace the AI workbench's front-door permissions.
It complements them with user-level, field-level and row-level decisions at
the point where enterprise data is queried.
"""

from __future__ import annotations

import json
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Iterable

SENSITIVITY_LEVELS = {
    "public": 0,
    "internal": 1,
    "confidential": 2,
    "restricted": 3,
}


class AuthError(PermissionError):
    """Raised when a bearer token is missing or unknown."""


class PolicyError(ValueError):
    """Raised when policy files are invalid."""


@dataclass(frozen=True)
class User:
    id: str
    name: str
    role: str
    regions: tuple[str, ...]
    token: str
    max_rows: int | None = None

    def __repr__(self) -> str:  # avoid leaking tokens in logs
        return f"User(id={self.id!r}, role={self.role!r})"


@dataclass(frozen=True)
class Decision:
    allowed: bool
    reason: str
    regions: tuple[str, ...]
    mask_fields: tuple[str, ...]
    max_rows: int
    policy_id: str


class Policy:
    def __init__(self, data: dict[str, Any], users: list[dict[str, Any]]):
        self.data = data
        self.roles: dict[str, dict[str, Any]] = data.get("roles", {})
        if not self.roles:
            raise PolicyError("Policy must define at least one role.")
        self.users_by_token: dict[str, User] = {}
        self.users_by_id: dict[str, User] = {}
        for raw in users:
            try:
                user = User(
                    id=str(raw["id"]),
                    name=str(raw.get("name", raw["id"])),
                    role=str(raw["role"]),
                    regions=tuple(raw.get("regions") or self._role_regions(str(raw["role"]) )),
                    token=str(raw["token"]),
                    max_rows=raw.get("max_rows"),
                )
            except KeyError as exc:
                raise PolicyError(f"User entry is missing required key: {exc}") from exc
            if user.role not in self.roles:
                raise PolicyError(f"User '{user.id}' references unknown role '{user.role}'.")
            if user.token in self.users_by_token:
                raise PolicyError(f"Duplicate token for user '{user.id}'.")
            self.users_by_token[user.token] = user
            self.users_by_id[user.id] = user

    @classmethod
    def load(cls, policy_path: str | Path, users_path: str | Path) -> "Policy":
        policy_file = Path(policy_path).expanduser().resolve()
        users_file = Path(users_path).expanduser().resolve()
        try:
            policy_data = json.loads(policy_file.read_text(encoding="utf-8"))
            users_data = json.loads(users_file.read_text(encoding="utf-8"))
        except FileNotFoundError as exc:
            raise PolicyError(f"Policy or users file not found: {exc}") from exc
        except json.JSONDecodeError as exc:
            raise PolicyError(f"Invalid JSON in policy/users file: {exc}") from exc
        return cls(policy_data, users_data.get("users", []))

    def _role_config(self, role: str) -> dict[str, Any]:
        return self.roles.get(role, {})

    def _role_regions(self, role: str) -> tuple[str, ...]:
        regions = self._role_config(role).get("regions", ["*"])
        return tuple(str(r) for r in regions)

    def authenticate(self, token: str | None) -> User:
        if not token:
            raise AuthError("Missing bearer token.")
        user = self.users_by_token.get(token)
        if user is None:
            raise AuthError("Unknown bearer token.")
        return user

    def user_by_id(self, user_id: str) -> User:
        try:
            return self.users_by_id[user_id]
        except KeyError as exc:
            raise AuthError(f"Unknown user id: {user_id}") from exc

    def _base_decision(
        self,
        user: User,
        *,
        sensitivity: str,
        deny: bool,
        deny_reason: str,
        entity_mask_fields: Iterable[str] = (),
    ) -> Decision:
        role = self._role_config(user.role)
        regions = tuple(user.regions or self._role_regions(user.role))
        role_clearance = str(role.get("clearance", "internal"))
        required = SENSITIVITY_LEVELS.get(sensitivity, 1)
        available = SENSITIVITY_LEVELS.get(role_clearance, 1)
        mask_fields = tuple(role.get("mask_fields", [])) + tuple(entity_mask_fields)
        max_rows = int(user.max_rows or role.get("max_rows", 50))

        if deny:
            return Decision(False, deny_reason, regions, mask_fields, max_rows, f"role:{user.role}")
        if available < required:
            return Decision(
                False,
                f"Role clearance '{role_clearance}' is below required sensitivity '{sensitivity}'.",
                regions,
                mask_fields,
                max_rows,
                f"role:{user.role}",
            )
        return Decision(True, "allowed", regions, mask_fields, max_rows, f"role:{user.role}")

    def can_access_metric(self, user: User, metric_name: str, metric: dict[str, Any]) -> Decision:
        role = self._role_config(user.role)
        denied = metric_name in role.get("deny_metrics", [])
        return self._base_decision(
            user,
            sensitivity=str(metric.get("sensitivity", "internal")),
            deny=denied,
            deny_reason=f"Metric '{metric_name}' is explicitly denied for role '{user.role}'.",
        )

    def can_access_entity(self, user: User, entity_name: str, entity: dict[str, Any]) -> Decision:
        role = self._role_config(user.role)
        denied = entity_name in role.get("deny_entities", [])
        return self._base_decision(
            user,
            sensitivity=str(entity.get("sensitivity", "internal")),
            deny=denied,
            deny_reason=f"Entity '{entity_name}' is explicitly denied for role '{user.role}'.",
            entity_mask_fields=entity.get("mask_fields", []),
        )

    def can_access_document(self, user: User, sensitivity: str) -> Decision:
        return self._base_decision(
            user,
            sensitivity=sensitivity,
            deny=False,
            deny_reason="denied",
        )

    def filter_rows(self, rows: Iterable[dict[str, Any]], user: User, region_field: str = "region") -> list[dict[str, Any]]:
        regions = tuple(user.regions or self._role_regions(user.role))
        if regions == ("*",):
            return list(rows)
        return [row for row in rows if str(row.get(region_field, "")) in regions]

    def mask_row(self, row: dict[str, Any], mask_fields: Iterable[str]) -> dict[str, Any]:
        masked = dict(row)
        for field in mask_fields:
            if field in masked and masked[field] not in (None, "", "***"):
                masked[field] = "***"
        return masked

    def assert_region_allowed(self, user: User, region: str) -> None:
        regions = tuple(user.regions or self._role_regions(user.role))
        if regions != ("*",) and region not in regions:
            raise PermissionError(f"Region '{region}' is outside the user's allowed regions.")
