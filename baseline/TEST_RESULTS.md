# Baseline test results (pre-change)

Date: 2026-12-03. These are new measurements taken before any source edit.
They are separate from the historical measurements in `PHASE1_AUDIT.md` and
`backend/reports/**`.

## Recorded runs

| Check | Command | Result | Log |
|---|---|---|---|
| Backend unit/integration | `backend/.venv/Scripts/python.exe -m unittest discover -s backend/tests -v` with `TMP`/`TEMP`/`TMPDIR` set to a writable project directory | **42 run, 1 skipped, OK** | `logs/unittest_baseline.log` |
| Backend, same command without the temp override | as above, default `%TEMP%` | **7 errors**, all `chromadb.errors.InternalError: unable to open database file` while creating a fresh test index | `logs/unittest_without_tmp_override.log` |
| Frontend client tests | `node --test tests/chatApi.test.ts` | **7 pass, 0 fail** | `logs/node_test.log` |
| TypeScript | `npx tsc --noEmit` | **exit 0** | `logs/typescript.log` |
| Production build | `npm run build` | **exit 0**, 41 modules, `dist/assets/index-OqDV_AuT.js` | `logs/build.log` |

## Interpretation

- The seven backend errors are environmental, not application defects. ChromaDB
  1.5.9's native bindings create a temporary SQLite database during first-time
  migration, and this sandbox denies creating new files directly under the
  system temp directory. A plain `sqlite3` write and opening the existing
  `backend/.chroma` store both succeed. Pointing `TMP`, `TEMP` and `TMPDIR` at
  a writable project directory makes the exact same suite pass.
- The passing baseline is therefore 42 backend tests (1 explicit live-model
  test skipped by design), 7 frontend client tests, clean type checking and a
  successful production build.
- No live end-to-end latency measurement is recorded here. The historical
  5.785 s median and 15.66 s maximum in `PHASE1_AUDIT.md` remain prior evidence
  and are not re-labelled as a new result.
