"""Semantic manifest loading and validation.

A manifest is the enterprise-owned contract between business language and
physical data sources. It contains entities, metrics, periods, owners and
lineage. It deliberately does not contain credentials or raw data.
"""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any


class ManifestError(ValueError):
    """Raised when the semantic manifest is invalid."""


class Manifest:
    def __init__(self, data: dict[str, Any], path: Path):
        self.path = path
        self.data = data
        self.version = str(data.get("version", "0.1"))
        self.metrics: dict[str, dict[str, Any]] = data.get("metrics", {})
        self.entities: dict[str, dict[str, Any]] = data.get("entities", {})
        self._validate()

    @classmethod
    def load(cls, path: str | Path) -> "Manifest":
        manifest_path = Path(path).expanduser().resolve()
        if not manifest_path.exists():
            raise ManifestError(f"Manifest not found: {manifest_path}")
        try:
            data = json.loads(manifest_path.read_text(encoding="utf-8"))
        except json.JSONDecodeError as exc:
            raise ManifestError(f"Invalid JSON in manifest {manifest_path}: {exc}") from exc
        return cls(data, manifest_path)

    def _validate(self) -> None:
        if not isinstance(self.metrics, dict) or not self.metrics:
            raise ManifestError("Manifest must define at least one metric.")
        for name, metric in self.metrics.items():
            for key in ("name", "sql", "region_column", "sources", "periods"):
                if key not in metric:
                    raise ManifestError(f"Metric '{name}' is missing required key '{key}'.")
            if "/*REGION_FILTER*/" not in metric["sql"]:
                raise ManifestError(
                    f"Metric '{name}' SQL must contain the /*REGION_FILTER*/ marker."
                )
            if not isinstance(metric["periods"], dict) or not metric["periods"]:
                raise ManifestError(f"Metric '{name}' must define at least one period.")

    def metric(self, name: str) -> dict[str, Any]:
        try:
            return self.metrics[name]
        except KeyError as exc:
            raise ManifestError(f"Unknown metric: {name}") from exc

    def entity(self, name: str) -> dict[str, Any]:
        try:
            return self.entities[name]
        except KeyError as exc:
            raise ManifestError(f"Unknown entity: {name}") from exc

    def metric_summary(self, name: str) -> dict[str, Any]:
        metric = self.metric(name)
        return {
            "metric": name,
            "name": metric.get("name", name),
            "description": metric.get("description", ""),
            "definition": metric.get("definition", {}),
            "owner": metric.get("owner", "unknown"),
            "version": metric.get("version", "1.0"),
            "unit": metric.get("unit", ""),
            "sensitivity": metric.get("sensitivity", "internal"),
            "sources": metric.get("sources", []),
            "dimensions": metric.get("dimensions", {}),
            "periods": list(metric.get("periods", {}).keys()),
            "default_period": metric.get("default_period"),
        }
