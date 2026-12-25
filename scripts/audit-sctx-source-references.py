#!/usr/bin/env python3
"""Find exact SCTX source references in decoded APK CSV and UI JSON.

This is a read-only crosswalk audit. It uses exact, case-sensitive path tokens.
A path with the .sctx suffix is sufficient path evidence. A path without that
suffix is accepted only when its exact SCDB UUID occurs in the same CSV row or
JSON object. It never uses basename, fuzzy, prefix, or visual-similarity joins.
"""
from __future__ import annotations

import argparse
import csv
import json
from collections import defaultdict
from pathlib import Path
from typing import Any


NAMESPACES = (
    ("2d", "2d-assets/manifest.json"),
    ("3d", "3d-assets/manifest.json"),
    ("attachment", "attachment-assets/manifest.json"),
)


def read_json(path: Path) -> Any:
    with path.open("r", encoding="utf-8") as handle:
        return json.load(handle)


def split_tokens(value: str) -> set[str]:
    """Split exact pipe-delimited SC texture references without case folding."""
    return {piece.strip() for piece in value.split("|") if piece.strip()}


def strip_assets_prefix(value: str) -> str:
    return value[7:] if value.startswith("assets/") else value


def load_candidates(catalog_root: Path) -> list[dict[str, Any]]:
    candidates: dict[str, dict[str, Any]] = {}
    for namespace, manifest_rel in NAMESPACES:
        manifest = read_json(catalog_root / manifest_rel)
        for item in manifest.get("assets", []):
            filename = str(item.get("asset_filename") or item.get("asset_path") or "")
            if not filename.endswith(".sctx"):
                continue
            filename = strip_assets_prefix(filename)
            if filename not in candidates:
                candidates[filename] = {
                    "path": filename,
                    "namespaces": [],
                    "storedPaths": [],
                    "uuidValues": [],
                    "sourceReferences": [],
                    "basePathWithoutExtensionHits": [],
                }
            candidate = candidates[filename]
            if namespace not in candidate["namespaces"]:
                candidate["namespaces"].append(namespace)
            stored = item.get("stored_path")
            if stored and stored not in candidate["storedPaths"]:
                candidate["storedPaths"].append(stored)

    asset_map_manifest = read_json(catalog_root / "asset-map/manifest.json")
    asset_chunks = asset_map_manifest.get("chunks", {}).get("assets", [])
    uuid_by_filename: dict[str, set[str]] = defaultdict(set)
    for chunk in asset_chunks:
        payload = read_json(catalog_root / "asset-map" / str(chunk["path"]))
        for record in payload.get("assets", []):
            filename = str(record.get("asset_filename") or "")
            if filename.endswith(".sctx") and record.get("uuid"):
                uuid_by_filename[strip_assets_prefix(filename)].add(str(record["uuid"]))

    for path, candidate in candidates.items():
        candidate["uuidValues"] = sorted(uuid_by_filename.get(path, set()))
        candidate["uuidStatus"] = (
            "UNIQUE" if len(candidate["uuidValues"]) == 1
            else "MISSING" if not candidate["uuidValues"]
            else "AMBIGUOUS"
        )
        candidate["uuid"] = (
            candidate["uuidValues"][0] if len(candidate["uuidValues"]) == 1 else None
        )
        candidate["pathWithoutExtension"] = path[:-5]
    return [candidates[path] for path in sorted(candidates)]


def add_reference(
    candidate: dict[str, Any],
    *,
    source_file: str,
    location: str,
    fields: list[str],
    match_type: str,
    matched_tokens: list[str],
) -> None:
    evidence = {
        "sourceFile": source_file,
        "location": location,
        "fields": sorted(set(fields)),
        "matchType": match_type,
        "matchedTokens": sorted(set(matched_tokens)),
    }
    key = (
        evidence["sourceFile"], evidence["location"], evidence["matchType"],
        tuple(evidence["matchedTokens"]),
    )
    existing = {
        (row["sourceFile"], row["location"], row["matchType"], tuple(row["matchedTokens"]))
        for row in candidate["sourceReferences"]
    }
    if key not in existing:
        candidate["sourceReferences"].append(evidence)


def scan_record(
    candidates_by_full_token: dict[str, list[dict[str, Any]]],
    candidates_by_base_token: dict[str, list[dict[str, Any]]],
    fields: dict[str, str],
    *,
    source_file: str,
    location: str,
) -> None:
    tokens_by_field = {
        key: split_tokens(value)
        for key, value in fields.items()
        if isinstance(value, str)
    }
    all_tokens = set().union(*tokens_by_field.values()) if tokens_by_field else set()
    path_matches: dict[str, tuple[dict[str, Any], set[str]]] = {}
    for token in all_tokens:
        canonical = strip_assets_prefix(token)
        for candidate in candidates_by_full_token.get(canonical, []):
            slot = path_matches.setdefault(candidate["path"], (candidate, set()))
            slot[1].add(token)
    for candidate, matched_tokens in path_matches.values():
        matched_fields = [
            key for key, values in tokens_by_field.items()
            if values.intersection(matched_tokens)
        ]
        add_reference(
            candidate,
            source_file=source_file,
            location=location,
            fields=matched_fields,
            match_type="EXACT_PATH",
            matched_tokens=list(matched_tokens),
        )

    for token in all_tokens:
        for candidate in candidates_by_base_token.get(token, []):
            if candidate.get("uuid") and candidate["uuid"] in all_tokens:
                matched_fields = [
                    key for key, values in tokens_by_field.items()
                    if token in values or candidate["uuid"] in values
                ]
                add_reference(
                    candidate,
                    source_file=source_file,
                    location=location,
                    fields=matched_fields,
                    match_type="EXACT_PATH_WITHOUT_EXTENSION_AND_UUID",
                    matched_tokens=[token, candidate["uuid"]],
                )
            else:
                candidate["basePathWithoutExtensionHits"].append({
                    "sourceFile": source_file,
                    "location": location,
                    "token": token,
                })


def walk_json(value: Any, pointer: str = ""):
    if isinstance(value, dict):
        fields = {
            str(key): item for key, item in value.items()
            if isinstance(item, str)
        }
        yield pointer or "/", fields
        for key, item in value.items():
            escaped = str(key).replace("~", "~0").replace("/", "~1")
            yield from walk_json(item, f"{pointer}/{escaped}")
    elif isinstance(value, list):
        for index, item in enumerate(value):
            yield from walk_json(item, f"{pointer}/{index}")


def iter_source_files(catalog_root: Path) -> list[Path]:
    roots = (
        catalog_root / "sig-csv-decoded",
        catalog_root / "2d-assets/files/ui",
    )
    files: list[Path] = []
    for root in roots:
        if not root.is_dir():
            raise FileNotFoundError(f"Required source directory is missing: {root}")
        files.extend(
            path for path in root.rglob("*")
            if path.is_file() and path.suffix.lower() in {".csv", ".json"}
        )
    return sorted(files)


def build_report(catalog_root: Path) -> dict[str, Any]:
    candidates = load_candidates(catalog_root)
    if not candidates:
        raise ValueError("No SCTX candidates were found in the APK manifests")

    by_full: dict[str, list[dict[str, Any]]] = defaultdict(list)
    by_base: dict[str, list[dict[str, Any]]] = defaultdict(list)
    for candidate in candidates:
        by_full[candidate["path"]].append(candidate)
        by_base[candidate["pathWithoutExtension"]].append(candidate)

    source_files = iter_source_files(catalog_root)
    scanned_counts = {"csv": 0, "json": 0}
    for path in source_files:
        relative = path.relative_to(catalog_root).as_posix()
        if path.suffix.lower() == ".csv":
            scanned_counts["csv"] += 1
            with path.open("r", encoding="utf-8-sig", newline="") as handle:
                reader = csv.DictReader(handle)
                for row in reader:
                    fields = {
                        str(key): str(value)
                        for key, value in row.items()
                        if key is not None and value is not None
                    }
                    scan_record(
                        by_full, by_base, fields,
                        source_file=relative,
                        location=f"row:{reader.line_num}",
                    )
        else:
            scanned_counts["json"] += 1
            document = read_json(path)
            for pointer, fields in walk_json(document):
                scan_record(
                    by_full, by_base, fields,
                    source_file=relative,
                    location=f"json-pointer:{pointer}",
                )

    for candidate in candidates:
        candidate["sourceReferences"].sort(
            key=lambda row: (row["sourceFile"], row["location"], row["matchType"])
        )
        candidate["basePathWithoutExtensionHits"].sort(
            key=lambda row: (row["sourceFile"], row["location"])
        )
        if candidate["sourceReferences"]:
            methods = {row["matchType"] for row in candidate["sourceReferences"]}
            candidate["sourceReferenceStatus"] = (
                "EXACT_PATH_AND_UUID_REFERENCE"
                if "EXACT_PATH_WITHOUT_EXTENSION_AND_UUID" in methods
                else "EXACT_PATH_REFERENCE"
            )
        elif candidate["basePathWithoutExtensionHits"]:
            candidate["sourceReferenceStatus"] = "PATH_WITHOUT_EXTENSION_ONLY"
        else:
            candidate["sourceReferenceStatus"] = "NO_EXACT_SOURCE_REFERENCE_IN_SCANNED_TEXT"

    exact_count = sum(bool(row["sourceReferences"]) for row in candidates)
    namespace_counts = {}
    for namespace in ("2d", "3d", "attachment"):
        subset = [row for row in candidates if namespace in row["namespaces"]]
        namespace_counts[namespace] = {
            "sctxCount": len(subset),
            "withExactSourceReference": sum(bool(row["sourceReferences"]) for row in subset),
            "withoutExactSourceReference": sum(not row["sourceReferences"] for row in subset),
            "assetMapUuidUnique": sum(row["uuidStatus"] == "UNIQUE" for row in subset),
            "assetMapUuidMissing": sum(row["uuidStatus"] == "MISSING" for row in subset),
            "assetMapUuidAmbiguous": sum(row["uuidStatus"] == "AMBIGUOUS" for row in subset),
        }
    uuid_verified = sum(row["uuidStatus"] == "UNIQUE" for row in candidates)
    uuid_missing = sum(row["uuidStatus"] == "MISSING" for row in candidates)
    uuid_ambiguous = sum(row["uuidStatus"] == "AMBIGUOUS" for row in candidates)
    return {
        "schemaVersion": 1,
        "reportType": "apk-sctx-exact-source-reference-audit",
        "catalog": {
            "gameDataVersion": "19.32.2",
            "sourceApkBuildVersion": "19.32.4",
            "sourceApkSha256": "99b5441d2a85602801d3eedb14f37240641716f6e295c1c8a8dac5809d210bb0",
        },
        "scope": (
            "Read-only exact path and UUID references in decoded APK CSV tables "
            "and extracted 2D/UI JSON configs. This does not inspect binary SC "
            "texture tables, shader/runtime bindings, or infer item artwork mappings."
        ),
        "matchingPolicy": (
            "Case-sensitive exact path equality, optionally with an assets/ prefix. "
            "An extensionless path is accepted only when the exact SCDB UUID appears "
            "in the same CSV row or JSON object. No basename, substring, prefix, "
            "fuzzy, or visual-similarity matching."
        ),
        "summary": {
            "uniqueSctxPaths": len(candidates),
            "assetMapUniqueUuidCount": uuid_verified,
            "assetMapUuidMissingCount": uuid_missing,
            "assetMapUuidAmbiguousCount": uuid_ambiguous,
            "sourceFilesScanned": len(source_files),
            "csvFilesScanned": scanned_counts["csv"],
            "uiJsonFilesScanned": scanned_counts["json"],
            "withExactSourceReference": exact_count,
            "withoutExactSourceReference": len(candidates) - exact_count,
            "pathWithoutExtensionOnlyCandidates": sum(
                row["sourceReferenceStatus"] == "PATH_WITHOUT_EXTENSION_ONLY"
                for row in candidates
            ),
            "namespaceCounts": namespace_counts,
            "sourceBytesModified": False,
            "artworkMappingsCreated": 0,
            "runtimeApprovalsChanged": 0,
        },
        "candidates": candidates,
    }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--catalog-root", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--strict", action="store_true")
    args = parser.parse_args()

    report = build_report(args.catalog_root)
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(
        json.dumps(report, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
    )
    print(json.dumps(report["summary"], ensure_ascii=False, indent=2))
    if args.strict:
        summary = report["summary"]
        if summary["uniqueSctxPaths"] != 945:
            raise SystemExit("Expected 945 unique SCTX paths from the three APK manifests")
        if summary["assetMapUniqueUuidCount"] + summary["assetMapUuidMissingCount"] + summary["assetMapUuidAmbiguousCount"] != summary["uniqueSctxPaths"]:
            raise SystemExit("SCDB UUID status totals do not account for every SCTX path")
        if summary["assetMapUuidAmbiguousCount"] != 0:
            raise SystemExit("One or more SCTX paths have conflicting SCDB UUID values")
        if summary["sourceFilesScanned"] == 0:
            raise SystemExit("No source text files were scanned")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
