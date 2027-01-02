# Static gates of the variants (full run)

Date 2026-12-21. The mechanical gates come from `evals/icm/contentdiff.py` (gates 1-4 and 7), skillcheck, doccheck, `scripts/sync_shared.py --check`, and the tests of the repository. Gate 6 uses 2 blind agents for each B, one for each direction. The moves files list each unit that is only in one variant, with its reason.

## Results

| Variant | Gates 1-4 | Moves file | skillcheck | doccheck | Other checks |
|---|---|---|---|---|---|
| B doc-howto | pass | `moves-doc-howto.json` | 0 errors, 0 warnings | 0 errors, 0 warnings | sync 0 stale |
| B refine | pass | `moves-refine.json` | 0 errors, 1 warning (SK-PORT on `argument-hint`, also in A) | 0 errors, 0 warnings | sync 0 stale |
| B aspnetcore (`--whole`: SKILL.md and references) | pass | `moves-aspnetcore.json` | 0 errors, 0 warnings | 0 errors, 5 warnings (also in A) | sync 0 stale. 789 tests OK on `icm/b` |
| C aspnetcore | pass | `moves-aspnetcore-C.json` | 0 errors, 0 warnings | 0 errors, 1 warning (also in A) | SKILL.md is 20,734 bytes, over the 20,000-byte test limit |
| A-long doc-howto | not needed | none | not run | not run | A plus an HTML comment of filler lines, to 9,176 bytes |

## Gate 6: blind semantic diff

The reports are in `gate6/`. Direction 1 compares A ("first") with B ("second"), direction 2 compares B with A.

| Skill | A facts missing in B | Changes in what the agent must do (direction 1) |
|---|---|---|
| doc-howto | none | An Audit pass before the output. A Checkpoints row after step 8 for each mode. |
| refine | none | An Audit row that needs 0 checker errors (also in `references/refine.md`). Checkpoints rows that copy steps 4 and 6 of `references/refine.md`. |
| aspnetcore | none | A Checkpoints row for a decision without an accepted answer (stack rule 4). A Checkpoints row for a new package (`stack-rules.md` section 5). A step order. The instruction to read only the routed file and section. The 17-item review list is in `references/review-checklist.md` now. |

Direction 2 lists only the ICM parts of B (Inputs, Outputs, Checkpoints, and Audit tables, and the routing lines) as missing in A. No direction found a missing or changed fact of the domain.

## What B is

B is the ICM conventions as pinned (`pinned/SOURCE.md`), applied to the skill. This includes the Checkpoints and the Audit sections. So B changes the structure, and it also adds the stops and the audit pass of these sections. The test measures this whole package. The length-matched control A-long separates the effect of the length for doc-howto, and C separates the effect of the routing alone for aspnetcore.
