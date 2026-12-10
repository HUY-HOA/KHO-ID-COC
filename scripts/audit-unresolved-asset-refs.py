#!/usr/bin/env python3
"""Audit unresolved logic-to-asset references without guessing mappings."""
from __future__ import annotations

import argparse
import json
import sys
from collections import Counter, defaultdict
from pathlib import Path
from typing import Any


def read_json(path: Path) -> dict[str, Any]:
    try:
        value = json.loads(path.read_text(encoding="utf-8"))
    except FileNotFoundError as error:
        raise SystemExit(f"Missing catalog file: {path}") from error
    except json.JSONDecodeError as error:
        raise SystemExit(f"Invalid JSON in {path}: {error}") from error
    if not isinstance(value, dict):
        raise SystemExit(f"Expected a JSON object in {path}")
    return value


def safe_path(root: Path, relative: str) -> Path:
    candidate = (root / relative).resolve()
    try:
        candidate.relative_to(root.resolve())
    except ValueError as error:
        raise SystemExit(f"Unsafe relative path in manifest: {relative}") from error
    return candidate


def catalog_root(explicit: str | None) -> Path:
    if explicit:
        root = Path(explicit).resolve()
    else:
        latest = read_json(Path("data/latest.json"))
        version = latest.get("active_catalog", {}).get("game_data_version")
        if not version:
            raise SystemExit("data/latest.json has no active_catalog.game_data_version")
        root = (Path("data/generated") / str(version)).resolve()
    if not root.is_dir():
        raise SystemExit(f"Catalog version directory does not exist: {root}")
    return root


def audit_bucket(reference: dict[str, Any]) -> str:
    """A conservative review bucket, not a new mapping/status."""
    relation = str(reference.get("relation") or "")
    field = str(reference.get("field") or "")
    if relation == "asset_export_or_file_stem" or field.endswith("ExportName"):
        return "export_reference_missing_exact_container_join"
    if field.endswith("SWF") or relation == "asset_file_or_container":
        return "asset_reference_missing_exact_path_or_container_join"
    return "unresolved_reference_requires_source_audit"


def reference_key(reference: dict[str, Any]) -> tuple[str, str, str, str]:
    return (
        str(reference.get("table") or ""),
        str(reference.get("field") or ""),
        str(reference.get("relation") or ""),
        str(reference.get("status") or "missing_status"),
    )


def build_report(root: Path) -> dict[str, Any]:
    asset_root = safe_path(root, "asset-map")
    manifest = read_json(asset_root / "manifest.json")
    chunk_entries = manifest.get("chunks", {}).get("references")
    if not isinstance(chunk_entries, list):
        raise SystemExit("asset-map/manifest.json has no chunks.references list")

    status_counts: Counter[str] = Counter()
    grouped: dict[tuple[str, str, str, str], list[dict[str, Any]]] = defaultdict(list)
    reference_count = 0
    for chunk in chunk_entries:
        relative = str(chunk.get("path") or "")
        if not relative:
            raise SystemExit("Reference chunk has no path in asset-map manifest")
        payload = read_json(safe_path(asset_root, relative))
        refs = payload.get("references")
        if not isinstance(refs, list):
            raise SystemExit(f"Expected references array in {relative}")
        if len(refs) != int(chunk.get("record_count", -1)):
            raise SystemExit(
                f"Reference count mismatch in {relative}: "
                f"manifest={chunk.get('record_count')} actual={len(refs)}"
            )
        for reference in refs:
            if not isinstance(reference, dict):
                raise SystemExit(f"Invalid reference record in {relative}")
            reference_count += 1
            status = str(reference.get("status") or "missing_status")
            status_counts[status] += 1
            if status != "matched":
                grouped[reference_key(reference)].append(reference)

    declared_total = int(manifest.get("game_asset_reference_count", reference_count))
    declared_matched = int(manifest.get("game_asset_reference_matched_count", status_counts.get("matched", 0)))
    declared_unresolved = int(manifest.get("game_asset_reference_unresolved_count", reference_count - status_counts.get("matched", 0)))
    matched_count = status_counts.get("matched", 0)
    unresolved_count = reference_count - matched_count

    if reference_count != declared_total:
        raise SystemExit(f"Reference total mismatch: manifest={declared_total} actual={reference_count}")
    if matched_count != declared_matched:
        raise SystemExit(f"Matched total mismatch: manifest={declared_matched} actual={matched_count}")
    if unresolved_count != declared_unresolved:
        raise SystemExit(f"Unresolved total mismatch: manifest={declared_unresolved} actual={unresolved_count}")

    groups = []
    for key in sorted(grouped):
        table, field, relation, status = key
        records = grouped[key]
        values = sorted({str(item.get("value") or "") for item in records})
        groups.append({
            "table": table,
            "field": field,
            "relation": relation,
            "status": status,
            "audit_bucket": audit_bucket(records[0]),
            "reference_count": len(records),
            "unique_value_count": len(values),
            "unique_values": values,
            "references": records,
        })

    return {
        "schema_version": 1,
        "game_data_version": str(manifest.get("game_data_version") or root.name),
        "source_apk_build_version": manifest.get("source_apk_build_version"),
        "source_apk_sha256": manifest.get("source_apk_sha256"),
        "source_manifest": "asset-map/manifest.json",
        "counts": {
            "references": reference_count,
            "matched": matched_count,
            "unresolved": unresolved_count,
            "status_counts": dict(sorted(status_counts.items())),
            "unresolved_groups": len(groups),
            "unresolved_unique_values": len({
                (str(item.get("table") or ""), str(item.get("field") or ""), str(item.get("value") or ""))
                for records in grouped.values() for item in records
            }),
        },
        "classification_policy": (
            "Audit buckets group unresolved references by declared relation/field only. "
            "They do not infer a container, asset, GlobalID, or not_in_apk status."
        ),
        "groups": groups,
    }


def to_markdown(report: dict[str, Any]) -> str:
    counts = report["counts"]
    lines = [
        f"# Unresolved asset reference audit — {report['game_data_version']}",
        "",
        f"- References: **{counts['references']}**",
        f"- Matched: **{counts['matched']}**",
        f"- Unresolved: **{counts['unresolved']}**",
        f"- Unique table/field/value triples: **{counts['unresolved_unique_values']}**",
        "",
        "| Source table | Field | Relation | Count | Unique values | Observed values | Review bucket |",
        "|---|---|---|---:|---:|---|---|",
    ]
    for group in report["groups"]:
        observed = ", ".join(
            "`" + value.replace("|", "\\|").replace("`", "'") + "`"
            for value in group["unique_values"]
        )
        lines.append(
            f"| `{group['table']}` | `{group['field']}` | "
            f"`{group['relation']}` | {group['reference_count']} | "
            f"{group['unique_value_count']} | {observed} | `{group['audit_bucket']}` |"
        )
    lines.extend([
        "",
        "**Important:** these buckets are for review only. They do not infer a container, asset, GlobalID, or `not_in_apk` status.",
        "",
    ])
    return "\n".join(lines)


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Count and group unresolved APK-derived asset references without inventing mappings."
    )
    parser.add_argument("--version-root", help="Catalog directory; defaults to data/latest.json.")
    parser.add_argument("--format", choices=("json", "markdown"), default="json")
    parser.add_argument("--output", help="Optional output file. Defaults to stdout.")
    parser.add_argument("--summary-only", action="store_true", help="Omit individual unresolved reference rows.")
    return parser.parse_args()


def main() -> int:
    args = parse_args()
    root = catalog_root(args.version_root)
    report = build_report(root)
    if args.summary_only:
        report = {key: value for key, value in report.items() if key != "groups"}
    rendered = (
        json.dumps(report, ensure_ascii=False, indent=2) + "\n"
        if args.format == "json"
        else to_markdown(report)
    )
    if args.output:
        destination = Path(args.output).resolve()
        destination.parent.mkdir(parents=True, exist_ok=True)
        destination.write_text(rendered, encoding="utf-8")
    else:
        sys.stdout.write(rendered)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
