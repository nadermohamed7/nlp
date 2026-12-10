# Baseline and rollback snapshot

This directory is a **local rollback snapshot** taken before the devX support hub
implementation. It is not a Git repository and no Git metadata is created.

- `MANIFEST.sha256` — SHA-256 of every project source file that may change, with
  paths relative to the project root.
- `files/` — byte-for-byte copies of those files at baseline time.
- `TEST_RESULTS.md` — recorded test/build results before edits, separated from
  any later measurement.
- `DECISIONS.md` — binding implementation decisions supplied by the user.

Restore procedure: copy `files/` over the project root, then rebuild the
frontend and switch the index back to the baseline collection recorded in
`backend/reports/` (see `DECISIONS.md`). Never restore a partial combination:
source definition, generated data, index selection and frontend build must match.

The snapshot deliberately excludes `node_modules/`, `dist/`, `backend/.chroma*`,
`__pycache__`, model caches, and historical reports.
