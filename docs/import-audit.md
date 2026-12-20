# Import and secret-scan audit

Audit date: 2026-12-20. Local import remains blocked: `git init -b main` failed because workspace policy makes `.git` read-only. No actual local staging or commit exists. An explicit temporary Git directory under `/tmp` is used only for staging inspection. No enclosing-repository writes, remote configuration, push, network requests, experiment runs, or hardware actions.

## File policy

Initial inventory: 42,054 existing files/symlinks, 11,968,045,714 bytes. `.gitignore` excludes 41,752 existing files/symlinks. Proposed import retains 302 existing source/result files plus 14 newly added ignore/documentation files: 316 total. Existing files were preserved; the initial regular-file snapshot checks paths, sizes and modification timestamps. Three directory symlinks were discovered at the first staging check, then explicitly ignored and added to the final metadata audit. Their targets were not changed.

All 11 existing files above 50,000,000 bytes are covered by model/environment ignores. No Git ignore pattern can enforce file size dynamically; future staged blobs need the gate in `local-import.md`. Small result CSV/JSON/PNG, scripts, Arduino sketches, STLs, and original 3MF archives stay eligible.

Ignored groups: model directories, checkpoint formats, training weights/embeddings; Hugging Face and LLM caches; Python environments/bytecode; temporary directories; Arduino toolchain/build directories and CLI binaries; extracted 3MF files; desktop metadata; environment filenames. Cache/model/environment symlinks are also ignored without trailing-slash-only patterns. No files were removed to implement these rules.

## Scan scope and findings

Every proposed committed file is checked. Scan reads all bytes, additionally decodes archive members (DOCX and 3MF) and extracts PDF text with local `pdftotext`. No extraction failures. It checks OpenAI/Hugging Face/GitHub/AWS key patterns, Bearer markers, password assignments, generic token words, private-key headers, environment filenames, email addresses, and phone-like numbers. Binary byte scans can produce accidental text patterns; text drawn into raster pixels is not OCR-scanned. This is a heuristic audit, not proof that every possible encoded secret is absent.

No API credential, password assignment, private-key header, or environment-file hit was found among eligible files. 44 paths have literal/heuristic flags below; values are not reproduced. No finding was silently discarded or redacted into an existing file. Flagged files remain eligible; flags are recorded for review.

Context review: generic terminology includes model-generation budgets and a plastic game object. Phone-like sequences occur in parameter/storage counts, paths/session IDs, SVG coordinates, PDF font metrics, and MakerWorld user IDs. Email-like sequences occur in compressed archive/image bytes; decoded archive metadata did not contain corresponding addresses. The separate email in `local-import.md` is the owner-requested public co-author attribution. Bearer references in new docs describe the scan, not authentication values. This audit document itself contains scan vocabulary, so it is also flagged.

## Every flagged path and type

| Path | Type(s) |
|---|---|
| `02 Reasoning layer vs vision-only (2026-10-30)/README.md` | Token keyword |
| `02 Reasoning layer vs vision-only (2026-10-30)/codex_err.log` | Phone-like number; Token keyword |
| `02 Reasoning layer vs vision-only (2026-10-30)/codex_run.log` | Token keyword |
| `02 Reasoning layer vs vision-only (2026-10-30)/download_inventory.json` | Phone-like number |
| `02 Reasoning layer vs vision-only (2026-10-30)/estimates/Qwen2.5-0.5B-Instruct.status.json` | Phone-like number |
| `02 Reasoning layer vs vision-only (2026-10-30)/estimates/Qwen2.5-1.5B-Instruct.status.json` | Phone-like number |
| `02 Reasoning layer vs vision-only (2026-10-30)/estimates/SmolLM2-1.7B-Instruct.status.json` | Phone-like number |
| `02 Reasoning layer vs vision-only (2026-10-30)/estimates/SmolLM2-360M-Instruct.status.json` | Phone-like number |
| `02 Reasoning layer vs vision-only (2026-10-30)/logs/prefetch.log` | Phone-like number |
| `02 Reasoning layer vs vision-only (2026-10-30)/make_material_data.py` | Token keyword |
| `02 Reasoning layer vs vision-only (2026-10-30)/material_model_research.json` | Phone-like number |
| `02 Reasoning layer vs vision-only (2026-10-30)/material_training.csv` | Token keyword |
| `02 Reasoning layer vs vision-only (2026-10-30)/model_research.json` | Phone-like number |
| `02 Reasoning layer vs vision-only (2026-10-30)/reporting.py` | Token keyword |
| `02 Reasoning layer vs vision-only (2026-10-30)/scaling.png` | Email address |
| `02 Reasoning layer vs vision-only (2026-10-30)/scaling.svg` | Phone-like number |
| `02 Reasoning layer vs vision-only (2026-10-30)/summary.md` | Phone-like number; Token keyword |
| `02b Exp02 rerun (2026-11-02)/README.md` | Token keyword |
| `02b Exp02 rerun (2026-11-02)/_original_results/summary.md` | Phone-like number; Token keyword |
| `02b Exp02 rerun (2026-11-02)/_run1_cached_sol/summary.md` | Phone-like number; Token keyword |
| `02b Exp02 rerun (2026-11-02)/codex_err.log` | Phone-like number; Token keyword |
| `02b Exp02 rerun (2026-11-02)/codex_run.log` | Token keyword |
| `02b Exp02 rerun (2026-11-02)/download_inventory.json` | Phone-like number |
| `02b Exp02 rerun (2026-11-02)/estimates/Qwen2.5-0.5B-Instruct.status.json` | Phone-like number |
| `02b Exp02 rerun (2026-11-02)/estimates/Qwen2.5-1.5B-Instruct.status.json` | Phone-like number |
| `02b Exp02 rerun (2026-11-02)/estimates/SmolLM2-1.7B-Instruct.status.json` | Phone-like number |
| `02b Exp02 rerun (2026-11-02)/estimates/SmolLM2-360M-Instruct.status.json` | Phone-like number |
| `02b Exp02 rerun (2026-11-02)/logs/Qwen2.5-3B-Instruct-4bit.log` | Phone-like number |
| `02b Exp02 rerun (2026-11-02)/logs/prefetch.log` | Phone-like number |
| `02b Exp02 rerun (2026-11-02)/make_material_data.py` | Token keyword |
| `02b Exp02 rerun (2026-11-02)/material_model_research.json` | Phone-like number |
| `02b Exp02 rerun (2026-11-02)/material_training.csv` | Token keyword |
| `02b Exp02 rerun (2026-11-02)/model_research.json` | Phone-like number |
| `02b Exp02 rerun (2026-11-02)/reporting.py` | Token keyword |
| `02b Exp02 rerun (2026-11-02)/scaling.svg` | Phone-like number |
| `02b Exp02 rerun (2026-11-02)/summary.md` | Phone-like number; Token keyword |
| `Abstract - Physical Intuition for Robotic Grasping (2026-10-31).pdf` | Phone-like number |
| `Gripper rig order (2026-11-07)/sol_order.log` | Token keyword |
| `docs/import-audit.md` | Bearer marker; Token keyword |
| `docs/local-import.md` | Bearer marker; Email address; Token keyword |
| `gripper-cad/astra/gripper_mgn7c.3mf` | Email address; Phone-like number |
| `gripper-cad/scripts/mg995/build.py` | Phone-like number |
| `gripper-cad/scripts/mg995/verify.py` | Phone-like number |
| `gripper-cad/src/gripper_mgn7c.3mf` | Email address; Phone-like number |

## Provenance and limits

Both gripper archives embed MakerWorld Exclusive License. Original designer attribution and third-party/derivative distinction are recorded in `provenance.md`; a permissive project-wide license was not invented. The redesign is not test-printed or test-fitted according to its existing README.

Rerun CSV has 5,040 rows / 14 arms while its verification text says 4,680 / 13; existing records are unchanged. Model-supplied truth and cached cloud replies limit interpretation. Exact ESP32 board suffix, current UART chip, installed dependency versions, and upload settings not recorded in source remain TBD.

Final staged byte total, largest blobs, and `git count-objects -vH` are measured after this report is written. Those figures describe the temporary audit index, not a successful local import. Commit hash: none; see `local-import.md` for the pending exact commit message and owner-requested trailer.
