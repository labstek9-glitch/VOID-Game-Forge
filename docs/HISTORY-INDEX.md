# Historical game-development recovery index

Game Forge preserves portable engineering knowledge instead of publishing a private project dump. The historical archive and earlier projects remain unchanged. This pass examined all 31 inventory shards (6,122 saved-file records, approximately 21.47 GB listed), matching 761 records with broad geometry, rendering, game, animation and toolchain keywords, of which 135 are ZIP candidates. This is a filename-based discovery count, not a verified count of original or usable tools; categories overlap, names misclassify, and later creations may not be in the archive snapshot. A narrower geometry-only filter found 68 records. The counts describe metadata, not recovered source bytes.

Seven selected archives were retrieved through authorized saved-file access; their byte sizes matched the inventory and their ZIP member CRCs all passed. Their 288 members were enumerated, with relevant source and technical receipts reviewed. This does not mean every member was read or safe to execute. No entire archival package, private conversation, personal asset, model weight or secret is distributed here. Eight relevant saved conversation contexts were sampled; several omitted messages. Search results were partial, so no claim is made that every conversation this year was recovered.

## Public reusable lanes

| Lane | Recovery/upgrade |
|---|---|
| Geometry | [Path sweeps and historical geometry](HISTORY-GEOMETRY.md); [`path_sweep.py`](../tools/path_sweep.py); bounded historical [`mesh-topology.mjs`](../legacy/mesh-topology.mjs) checks indexed topology, winding, normals, UVs and skin weight inputs. |
| Asset creation | [Room, character and prop development](HISTORY-ASSETS.md); [`uv_density.py`](../tools/uv_density.py) checks texture density and anisotropy. |
| Graphics | [Visual improvement history](HISTORY-LOOKDEV.md), preserving the chosen art direction and benchmarking real changes. |
| Performance | [Historical profiling and new spatial query](HISTORY-PERFORMANCE.md); [`spatial_pairs.py`](../tools/spatial_pairs.py) has exact differential checks on sparse and dense AABBs. |
| Blood/native | [Historical Blood and build workflow](HISTORY-BLOOD.md); scoped measured evidence and native/VM constraints. |

## Additional historical receipts reviewed

These are statements recorded in the original deliverables. They are not current Game Forge tests, current performance claims or blanket asset publication permission.

- **November editable room:** separate geometry for peeling paint, cracks, scratches, wear, grime and actual wall openings; preview albedo and roughness. The original receipt reported 150 tests passing and a bundled build. A detail slider reduced independently generated chips (102 to 30) and undo restored them; a successful GLB export was recorded, but reimport was not checked in that specific receipt. Keep material layers optional and editable, with undo and correct scale.
- **November world authoring prototype:** 121 fixed-seed vehicle dimension fixtures, 13 generic prop recipes, valid finite indexed geometry and independent GLB loading for representative car, human and mixed scene. Browser tests used software rendering; a narrow viewport was simulated, not tested on physical iPhone. A 19-joint export was a joint guide, not a skinned rig. Separate renderer, export and interaction claims.
- **November geometry and reference pipeline:** independent GLB validation of one stylized skinned human and one synthetic two-view hull; synthetic masks achieved full IoU on that fixture, not on real photos. Two-view silhouette intersections cannot recover hidden concavities, and luminance relief is not depth reconstruction. Original source integration was not rebuilt into its prior release HTML.
- **Woodland reference reconstruction:** archived scene reopened with 298 editable meshes and 126 curves, independently assigned materials and a composition camera. Six of seven approximate visible landmark checks met a 2.5%-of-frame-width threshold; the remaining landmark failed at 2.66%. Hidden sides were reconstructed, not scanned. The original scene is posed, not a complete animation rig. Reference was packed for viewport inspection only, not projected onto final geometry.
- **Offline cutscene mastering:** frame-snapped timelines, deterministic transitions, dialogue duration fitting, and decode QC were documented in an FFmpeg wrapper. Preserve actual render resolution and distinguish encoded frame rate from original rendered motion cadence. Do not use this as evidence of AI video generation, game performance, or automatic music licensing.
- **Historical tool and verification catalogs:** record equivalent-workload baselines, setup costs, independent AI or human review, exact artifact hashes, rejected candidates, and target platform. Tool inventories are not automatic installation approvals.

## Continue recovery without losing provenance

1. Select another archived package from metadata. Obtain the authorized bytes, verify size, digest when recorded, and ZIP integrity before opening source. Do not blindly execute old scripts.
2. Inspect relevant code, data origins, license and referenced dependencies. Do not migrate credentials, private identifiers, raw chat logs, personal photos, unrelated projects, or third-party assets without rights. For code with unclear rights, implement a neutral original equivalent.
3. Integrate a discrete function into a separate lane; preserve existing engine, scene, style and gameplay. Test with synthetic inputs and reference outputs, then document limits. Keep old assets untouched.
4. Record historical evidence separately from freshly executed tests. No performance multiplier for a full game without measured frame time on it.
5. Review and publish only an allowlisted, rights-cleared contribution; retain exact source/version receipt privately. Remaining archive candidates are pending triage, not silently marked complete.

The current public modules represent the first focused recovery batches, not a full-year source mirror. External contributors may use the same process for other tools and styles.

## Additional bounded recovery: animation tracks

A separate saved studio package (937 members; ZIP integrity verified) and an earlier engineering learning log were reviewed. The original scalar-track implementation, camera evaluator, and fixed-point motion schedule informed a new independent [animation-track primitive](HISTORY-ANIMATION.md). Only generic original code and synthetic tests were added; no archival media or private projects were published. Eight new tests and 12,000 independently evaluated scalar samples passed.
