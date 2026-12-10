# APK artwork Base evidence review

## Purpose

This report joins each canonical artwork item identity to its exact source CSV row and records only Base-related evidence that is actually present in the supplied APK-derived catalog. It is a review aid; it does not change the canonical artwork registry.

Generated report:

`data/generated/19.32.2/artwork-registry/base-evidence-review.json`

## Rules

- Every item is checked by exact GlobalID, source table and source row index; the raw Name must match too.
- Literal HOME, BUILDER or GLOBAL values are emitted as candidates only when they appear explicitly in source fields.
- A numeric VillageType value is stored exactly as found and marked numeric_enum_unresolved. The script does not decode 0, 1 or any other number into a Base.
- Name hints such as a BB prefix or a village2 suffix are evidence for manual review only. They never set candidateBase.
- Conflicting literal values remain conflicts; they are not resolved by priority or name.
- The script does not modify artwork-registry/registry.json, create artwork mappings, or mark artwork VERIFIED.

## Build

From the repository root:

```bash
python3 -m py_compile scripts/build-artwork-base-evidence-review.py
python3 tests/test-build-artwork-base-evidence-review.py -v
python3 scripts/build-artwork-base-evidence-review.py --catalog-root data/generated/19.32.2
```

GitHub Actions workflow build-artwork-base-evidence-review.yml runs the regression tests, builds the versioned report, uploads it as an artifact and commits the report.

## Current 19.32.2 evidence snapshot

- 1,826 item identities checked against 1,826 exact raw source rows.
- 104 items have numeric Base-like enum values that still require the APK enum definition.
- 91 items have only name/table hints and no literal Base mapping.
- 1,631 items have no Base evidence in the item source row.
- 0 items were assigned a literal Base candidate in this inventory snapshot.

These groups are review statuses; they are not coverage percentages and do not imply that the remaining items do not exist in the game. Until a numeric enum definition or explicit source literal is available, the canonical item Base remains UNKNOWN.

## Next evidence required

Find the enum definition or an exact schema/reference in the owner-provided APK build. If it is stored in a binary or code resource, preserve the original bytes, decoder version, offsets/source references and hash. After the enum is established, add an explicit mapping rule with tests and review the affected items before changing canonical Base values.

## Updated status — 10/12/2026

The earlier numeric-enum review above is historical. The exact APK-decoded \`deeplinks.csv\` resource has since been used as enum evidence. The inventory builder accepts \`VillageType=0\` as HOME and \`VillageType=1\` as BUILDER only after verifying both \`OpenShop\` and \`OpenLayoutEditor\` parameter descriptions and the decoded CSV SHA-256 recorded in the same APK decode report.

Latest result: 104/1,826 items now have Base classifications (**1 HOME, 103 BUILDER**); 1,722 remain UNKNOWN. The canonical registry was regenerated and validated successfully in [workflow 48532688266](https://github.com/HUY-HOA/Clash-of-Clans-ID/actions/runs/48532688266). The separate schema/validator regression suite passed in [workflow 48532688571](https://github.com/HUY-HOA/Clash-of-Clans-ID/actions/runs/48532688571).

This changes item Base only. It does not mark any binary artwork VERIFIED or create an artwork mapping. The registry still has 1,904 candidates, all NEEDS_REVIEW, and zero item-to-artwork mappings. The earlier generated JSON report is not refreshed by this update and must not be treated as the current Base count; use the candidate inventory and canonical registry.
