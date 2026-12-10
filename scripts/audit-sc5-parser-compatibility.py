#!/usr/bin/env python3
"""Probe SC v5 containers with a pinned external parser without extracting or modifying them."""
from __future__ import annotations

import argparse
import hashlib
import importlib.util
import json
import shutil
import subprocess
import sys
from pathlib import Path, PurePosixPath
from typing import Any, Callable


PARSER_COMMIT = "9108080256a0df6cd772d81afdbc26047d79d78d"
PARSER_REPOSITORY = "https://github.com/obus-globus/sc5-parser"
SC_MIME = "application/vnd.supercell.sc"


class ParserAuditError(RuntimeError):
    pass


def require(ok: bool, message: str) -> None:
    if not ok:
        raise ParserAuditError(message)


def read_json(path: Path) -> dict[str, Any]:
    try:
        value = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        raise ParserAuditError(f"Cannot read valid JSON {path}: {exc}") from exc
    require(isinstance(value, dict), f"Expected a JSON object: {path}")
    return value


def load_header_auditor():
    source = Path(__file__).resolve().with_name("audit-sc-container-versions.py")
    spec = importlib.util.spec_from_file_location("audit_sc_headers_for_parser", source)
    require(spec is not None and spec.loader is not None,
            "Cannot load scripts/audit-sc-container-versions.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def safe_file(root: Path, value: Any) -> Path:
    raw = str(value or "")
    relative = PurePosixPath(raw)
    require(bool(raw) and not relative.is_absolute() and ".." not in relative.parts,
            f"Unsafe storage path: {raw!r}")
    path = (root / Path(*relative.parts)).resolve()
    try:
        path.relative_to(root.resolve())
    except ValueError as exc:
        raise ParserAuditError(f"Storage path escapes catalog root: {raw}") from exc
    require(path.is_file(), f"SC candidate file is missing: {raw}")
    return path


def audit_sc5_parser(
    catalog_root: Path,
    registry_path: Path,
    *,
    executable: str = "sc5-parser",
    timeout_seconds: int = 30,
    runner: Callable[..., Any] = subprocess.run,
) -> dict[str, Any]:
    require(timeout_seconds >= 1, "timeout_seconds must be positive")
    root = catalog_root.resolve()
    registry = read_json(registry_path)
    assets = registry.get("assets")
    require(isinstance(assets, list), "Canonical registry has no assets array")
    header_auditor = load_header_auditor()
    parser_path = shutil.which(executable)
    require(parser_path is not None or runner is not subprocess.run,
            f"SC v5 parser executable is not installed: {executable}")

    candidates = []
    for index, asset in enumerate(assets):
        require(isinstance(asset, dict), f"assets[{index}] is not an object")
        storage = str(asset.get("storagePath") or "")
        mime = str(asset.get("mimeType") or "").lower()
        is_sc = storage.lower().endswith(".sc") or mime == SC_MIME
        if not is_sc:
            continue
        require(storage.lower().endswith(".sc") and mime == SC_MIME,
                f"assets[{index}]: SC extension and MIME must agree")
        path = safe_file(root, storage)
        binary = path.read_bytes()
        digest = hashlib.sha256(binary).hexdigest()
        require(asset.get("sizeBytes") == len(binary),
                f"{storage}: size mismatch (registry={asset.get('sizeBytes')}, actual={len(binary)})")
        require(str(asset.get("sha256") or "").lower() == digest,
                f"{storage}: SHA-256 mismatch")
        header = header_auditor.parse_sc_header(binary)
        candidates.append((asset, path, header, digest, len(binary)))

    results = []
    status_counts: dict[str, int] = {}
    for asset, path, header, digest, size in candidates:
        version = header.get("version")
        item = {
            "assetId": asset.get("assetId"),
            "storagePath": asset.get("storagePath"),
            "sizeBytes": size,
            "sha256": digest,
            "version": version,
            "headerStatus": header.get("formatStatus"),
            "assetVerificationStatus": asset.get("assetVerificationStatus"),
        }
        if version != 5 or header.get("formatStatus") != "SC_V5_CANDIDATE":
            item["parserStatus"] = "SKIPPED_NON_V5_OR_INVALID_HEADER"
        else:
            try:
                completed = runner(
                    [str(parser_path or executable), str(path), "--info"],
                    capture_output=True,
                    text=True,
                    timeout=timeout_seconds,
                    check=False,
                )
                item["parserReturnCode"] = int(completed.returncode)
                item["parserStatus"] = "INFO_OK" if completed.returncode == 0 else "INFO_FAILED"
                item["stdout"] = str(completed.stdout or "")[:6000]
                item["stderr"] = str(completed.stderr or "")[:2000]
            except subprocess.TimeoutExpired as exc:
                item["parserStatus"] = "TIMEOUT"
                item["stdout"] = str(exc.stdout or "")[:2000]
                item["stderr"] = str(exc.stderr or "")[:2000]
        status = str(item["parserStatus"])
        status_counts[status] = status_counts.get(status, 0) + 1
        results.append(item)

    v5_count = sum(x.get("version") == 5 and x.get("headerStatus") == "SC_V5_CANDIDATE"
                   for x in results)
    v5_ok = sum(x.get("parserStatus") == "INFO_OK" for x in results)
    v5_fail = sum(x.get("parserStatus") in {"INFO_FAILED", "TIMEOUT"} for x in results)
    return {
        "schemaVersion": 1,
        "catalogFingerprint": registry.get("catalog", {}).get("gameDataVersion"),
        "reportType": "sc-v5-parser-compatibility-probe",
        "parser": {
            "repository": PARSER_REPOSITORY,
            "commit": PARSER_COMMIT,
            "license": "MIT",
            "operation": "--info (read-only; no extraction or modification)",
        },
        "sourceModified": False,
        "summary": {
            "scCandidates": len(results),
            "scV5HeaderCandidates": v5_count,
            "scV5InfoSucceeded": v5_ok,
            "scV5InfoFailedOrTimedOut": v5_fail,
            "skippedNonV5OrInvalid": len(results) - v5_count,
            "parserStatusCounts": dict(sorted(status_counts.items())),
        },
        "assets": results,
        "notes": [
            "Only exact SC v5 header candidates are passed to the SC v5 parser.",
            "The probe checks parser compatibility only; it does not extract exports, validate artwork mapping, or prove renderer readiness.",
            "Non-v5/invalid headers are retained as separate outcomes and are not forced through the v5 parser.",
            "The parser is installed transiently at a fixed commit and is not vendored into this repository.",
        ],
    }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--catalog-root", type=Path, required=True)
    parser.add_argument("--registry", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--timeout-seconds", type=int, default=30)
    parser.add_argument("--strict", action="store_true")
    args = parser.parse_args()
    try:
        report = audit_sc5_parser(
            args.catalog_root, args.registry,
            timeout_seconds=args.timeout_seconds,
        )
    except ParserAuditError as exc:
        print(f"SC5 PARSER AUDIT FAILED: {exc}", file=sys.stderr)
        return 1
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n",
                           encoding="utf-8")
    print(json.dumps(report["summary"], ensure_ascii=False, indent=2))
    if args.strict and report["summary"]["scV5InfoFailedOrTimedOut"]:
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
