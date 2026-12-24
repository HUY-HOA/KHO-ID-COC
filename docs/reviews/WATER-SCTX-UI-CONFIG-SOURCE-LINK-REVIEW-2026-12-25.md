# UI config exact reference review — image/water.sctx — 25/12/2026

**Repository:** `HUY-HOA/KHO-ID-COC`  
**Branch:** `audit/complete-apk-extraction-gaps-2026-12-23`  
**APK:** `clash-of-clans-19.32.4.apk`  
**Fingerprint:** `19.32.2`

## Kết quả

Đã tìm thấy một tham chiếu UI config chính xác cho `image/water.sctx` trong:

- Source config: `data/generated/19.32.2/2d-assets/files/ui/character_renderer.json`
- Root UI UUID: `092b2aca-a7cd-d569-2341-afcb8f8533fa`
- Child node: `placeholder`
- Child UUID: `67c2f72d-e277-4ae6-6dc2-7b4bd5c7a346`
- Component: `Image`, version 1
- Exact texture property: `image/water | 7e654e71-3ef5-79b4-3ec5-61ff4d2af77d`

Asset-map `by-path` xác nhận `image/water.sctx` trỏ đúng UUID `7e654e71-3ef5-79b4-3ec5-61ff4d2af77d`. Không dùng basename hoặc fuzzy matching; cả path và UUID đều trùng khớp.

## Binary integrity and texture metadata

| Property | Value |
|---|---|
| APK asset path | `assets/image/water.sctx` |
| Stored path | `2d-assets/image/water.sctx` |
| Size | 10,952 bytes |
| SHA-256 | `b611d7bc78ad660b74755b199f0b8d5a0972cabd76511c02cc8544d0e25a9296` |
| UUID | `7e654e71-3ef5-79b4-3ec5-61ff4d2af77d` |
| SCTX parse | `STRUCTURE_VALID` |
| Pixel format | `ASTC_RGBA8_6x6` |
| Dimensions | 256 × 256 |
| Mipmaps | 1 |
| Payload compression | Zstandard |
| Decoded payload size | 29,584 bytes |
| Decoded payload SHA-256 | `e39e0c27c21ddc91a4664bebefdeb1ed2085093f0de78a9a469e6c426e31d880` |
| Mipmap length/hash | PASS / MATCH |

## Interpretation boundary

This is an exact UI-config-to-asset reference. The component is a child named `placeholder` inside `CharacterRendererSchema`; its displayed bounds are 256 × 256 and its color transform multiplies alpha by 50.

What this proves:
- The UI config directly references the exact water texture path and UUID.
- The referenced binary exists in the APK catalog and passes size, SHA-256, SCTX structure, payload length and mipmap hash checks.

What this does not prove:
- It does not assign a GlobalID, skin, hero, village scenery or gameplay item.
- It does not establish a semantic role beyond the explicit UI config reference.
- It is not a Titan Engine or Android runtime screenshot.

## Reconciliation with the existing 2D SCTX source-link report

The existing `sctx-source-links.json` intentionally checks direct source fields in `logic/skins.Icon` and `logic/village_backgrounds.Icon/Thumbnail`. It therefore still labels `image/water.sctx` as `UNRESOLVED_SOURCE_LINK` within that narrower logic-table scope.

This supplemental UI reference does not change or overwrite that report or its 50 skin icon / 42 scenery source-reference records. It closes the separate question of whether this file is referenced anywhere in the extracted UI configuration.

**Decision:** retain the binary, asset-map UUID and new UI-config evidence. Do not manufacture a GlobalID or item artwork mapping. No APK source bytes, canonical artwork registry or runtime approval changed.
