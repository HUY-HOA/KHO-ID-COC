#!/usr/bin/env python3
"""Decode four exact-source, SHA-256-verified Grand Warden SCTX maps to PNG."""
from __future__ import annotations
import hashlib, importlib.util, json, os, sys
from pathlib import Path
ROOT = Path(os.environ.get("GITHUB_WORKSPACE", Path.cwd()))
CATALOG = ROOT / "data/generated/19.32.2"
ASSETS = CATALOG / "3d-assets"
OUT = Path(os.environ.get("OUTPUT_DIR", "/tmp/coc-id-lio-grand-warden-3d-sample"))
if os.environ.get("ODIN_DEPS_ROOT"):
    sys.path.insert(0, os.environ["ODIN_DEPS_ROOT"])
EXPECTED = {
    "Texture": "sc3d/tex_gw_default_26_ig_d.sctx",
    "NormalMap": "sc3d/tex_gw_default_26_ig_n.sctx",
    "MaterialMap": "sc3d/tex_gw_default_26_ig_m.sctx",
    "EmissionMap": "sc3d/tex_gw_default_26_ig_e.sctx",
}
GLOBAL_ID = "52000003"

def sha256(data):
    return hashlib.sha256(data).hexdigest()

def load_audit_module():
    source = ROOT / "scripts/audit-sctx-assets.py"
    spec = importlib.util.spec_from_file_location("coc_id_lio_audit_sctx", source)
    if spec is None or spec.loader is None:
        raise RuntimeError("Cannot load in-repository SCTX parser")
    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module
    spec.loader.exec_module(module)
    return module

def decode_one(field, relative_path, file_path, expected_sha, expected_size, audit, astc_decode):
    binary = file_path.read_bytes()
    actual_sha = sha256(binary)
    if len(binary) != expected_size or actual_sha != expected_sha:
        raise RuntimeError(f"{field}: binary size/SHA-256 mismatch")
    metadata = audit.parse_sctx(binary)
    if metadata.get("containerStatus") != "STRUCTURE_VALID":
        raise RuntimeError(f"{field}: SCTX container structure is invalid")
    texture = metadata.get("texture") or {}
    payload_meta = metadata.get("texturePayload") or {}
    main_meta = metadata.get("mainMetadata") or {}
    width = int(texture.get("width") or 0)
    height = int(texture.get("height") or 0)
    pixel_format = int(texture.get("pixelFormatId") or -1)
    if not (0 < width <= 8192 and 0 < height <= 8192):
        raise RuntimeError(f"{field}: unsafe dimensions {width}x{height}")
    astc = audit.ASTC_FORMATS.get(pixel_format)
    if astc is None:
        raise RuntimeError(f"{field}: unsupported ASTC format {pixel_format}")
    format_name, block_width, block_height = astc
    payload_offset = int(payload_meta.get("offset") or -1)
    if payload_offset < 0 or payload_offset > len(binary):
        raise RuntimeError(f"{field}: invalid payload offset")
    stored_payload = binary[payload_offset:]
    compression = str(payload_meta.get("compression") or "")
    expected_decoded = int(payload_meta.get("decodedLength") or texture.get("declaredDataLength") or 0)
    if not (0 < expected_decoded <= 512 * 1024 * 1024):
        raise RuntimeError(f"{field}: unsafe decoded payload size")
    if compression == "ZSTD":
        decoded_payload = audit.decompress_zstd(stored_payload, expected_decoded)
    elif compression == "RAW":
        decoded_payload = stored_payload
    else:
        raise RuntimeError(f"{field}: unsupported payload compression {compression!r}")
    if len(decoded_payload) != expected_decoded:
        raise RuntimeError(f"{field}: decoded payload size mismatch")
    mipmaps = main_meta.get("mipmaps")
    if not isinstance(mipmaps, list) or not mipmaps:
        raise RuntimeError(f"{field}: no mipmap descriptors")
    mip0 = mipmaps[0]
    if mip0.get("payloadStatus") != "VALID" or mip0.get("sizeStatus") != "MATCH":
        raise RuntimeError(f"{field}: mipmap 0 validation failed")
    if mip0.get("hashStatus") not in {"MATCH", "NOT_PRESENT"}:
        raise RuntimeError(f"{field}: mipmap 0 hash validation failed")
    mip_width = int(mip0.get("width") or 0)
    mip_height = int(mip0.get("height") or 0)
    start = int(mip0.get("offset") or 0)
    stop = int(mipmaps[1].get("offset")) if len(mipmaps) > 1 else len(decoded_payload)
    expected_length = int(mip0.get("expectedLength") or 0)
    if not (0 < mip_width <= 8192 and 0 < mip_height <= 8192):
        raise RuntimeError(f"{field}: invalid mipmap dimensions")
    if not (0 <= start <= stop <= len(decoded_payload)):
        raise RuntimeError(f"{field}: invalid mipmap byte range")
    mip_bytes = decoded_payload[start:stop]
    if expected_length <= 0 or len(mip_bytes) != expected_length:
        raise RuntimeError(f"{field}: mipmap byte length mismatch")
    bgra = astc_decode(mip_bytes, mip_width, mip_height, block_width, block_height)
    if len(bgra) != mip_width * mip_height * 4:
        raise RuntimeError(f"{field}: ASTC decoder returned unexpected byte count")
    from PIL import Image
    image = Image.frombytes("RGBA", (mip_width, mip_height), bgra, "raw", "BGRA")
    target_dir = OUT / "textures"
    target_dir.mkdir(parents=True, exist_ok=True)
    output_path = target_dir / (Path(relative_path).stem + ".png")
    image.save(output_path, format="PNG", optimize=True)
    image.close()
    png_bytes = output_path.read_bytes()
    return {
        "sourceField": field, "sourcePath": relative_path,
        "sourceSizeBytes": len(binary), "sourceSha256": actual_sha,
        "pixelFormatId": pixel_format, "pixelFormatName": format_name,
        "blockWidth": block_width, "blockHeight": block_height,
        "width": mip_width, "height": mip_height, "mipmapLevel": 0,
        "mipmapHashStatus": mip0.get("hashStatus"),
        "mipmapSizeStatus": mip0.get("sizeStatus"),
        "decodedPayloadSha256": payload_meta.get("decodedSha256"),
        "previewPng": output_path.name, "previewPngSizeBytes": len(png_bytes),
        "previewPngSha256": sha256(png_bytes), "status": "PASS",
    }

def main():
    import texture2ddecoder
    from PIL import Image  # noqa: F401
    links = json.loads((ASSETS / "logic-3d-asset-links.json").read_text("utf-8"))
    manifest = json.loads((ASSETS / "manifest.json").read_text("utf-8"))
    rows = {row.get("sourceField"): row for row in links["references"]
            if str(row.get("globalId")) == GLOBAL_ID}
    entries = {item["stored_path"]: item for item in manifest["assets"]}
    audit = load_audit_module()
    results = []
    for field, expected_path in EXPECTED.items():
        row = rows.get(field)
        if row is None or row.get("sourceValue") != expected_path:
            raise RuntimeError(f"{field}: exact GlobalID crosswalk missing")
        if row.get("binaryStatus") != "STORED_SIZE_SHA256_VERIFIED":
            raise RuntimeError(f"{field}: binary not marked verified")
        entry = entries.get(expected_path)
        if entry is None:
            raise RuntimeError(f"{field}: missing 3D manifest record")
        decoded = decode_one(field, row["storagePath"], CATALOG / row["storagePath"],
                              row["manifestSha256"], int(row["manifestSizeBytes"]),
                              audit, texture2ddecoder.decode_astc)
        if decoded["sourceSizeBytes"] != int(entry["size_bytes"]) or decoded["sourceSha256"] != entry["sha256"]:
            raise RuntimeError(f"{field}: catalog manifest cross-check failed")
        results.append(decoded)
    report = {
        "status": "PASS" if len(results) == 4 else "FAIL",
        "globalId": GLOBAL_ID, "previewOnly": True,
        "sourceBinariesModified": False, "externalTextureApiCalled": False,
        "textures": results,
        "notes": [
            "Only ASTC mipmap level 0 is decoded to a derivative PNG.",
            "Source SCTX files remain unchanged.",
            "MaterialMap channels are not interpreted by this decoder.",
            "EmissionMap is decoded separately and preserved without runtime channel assignment.",
        ],
    }
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / "sctx-preview-report.json").write_text(
        json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )
    print(json.dumps(report, ensure_ascii=False, indent=2))
    return 0 if report["status"] == "PASS" else 2

if __name__ == "__main__":
    raise SystemExit(main())
