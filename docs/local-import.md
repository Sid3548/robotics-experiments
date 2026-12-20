# Local import procedure and size gate

## Current state

`git init -b main` at this folder failed: `.git: Operation not permitted`. The session policy explicitly grants read-only access to this folder's `.git`, despite allowing other workspace writes. No local repository, local index, or commit was created. An enclosing home-directory Git repository exists; it was not modified. Do not run unqualified `git add` or `git commit` here until the local repository root is confirmed.

A temporary audit repository under `/tmp` stages this folder through an explicit external Git directory/work tree, solely to evaluate ignore rules, scan exact proposed files, and measure staged objects. It is not the requested local repository and is not a durable import. No remote is configured or used. Audit object statistics are reported in `import-audit.md`.

Only `.gitignore`, root README, `docs/*.md`, and READMEs in previously undocumented folders were added. Existing source, results, documents, model files, and existing READMEs remain unchanged. No global Git configuration or enclosing-repository state was changed.

## Finish after local .git becomes writable

Run from this exact folder in a session that allows local Git metadata writes. This is a pending procedure, not an executed commit. Stop immediately on any error:

```sh
set -e
repo_path='/Users/jsidharth/Desktop/Robotics Experiments'
cd "$repo_path"
if [ ! -e .git ]; then
  git init -b main
fi
python3 - <<'ROOT_CHECK'
import pathlib, subprocess
assert pathlib.Path(subprocess.check_output(['git', 'rev-parse', '--show-toplevel'], text=True).strip()).resolve() == pathlib.Path.cwd().resolve()
ROOT_CHECK
git add -A
```

Review the file list and re-scan all staged contents after any subsequent changes. Initial audit checks cover API-key prefixes, Bearer markers, password assignments, credential-like markers, generic token terms, environment filenames, email addresses, and phone-like numbers. Generic language-model terminology, scientific numbers, and binary byte coincidences require contextual review; the report lists those flags without copying their values. This heuristic scan does not guarantee detection of every possible secret encoding or text rendered inside images. New or unresolved sensitive hits must be excluded before committing; do not edit existing files to redact them under this task's constraint.

Apply the strict decimal 50 MB gate and print largest staged files and total raw size:

```sh
python3 - <<'SIZE_CHECK'
import os, subprocess
entries = subprocess.check_output(['git', 'ls-files', '--stage', '-z']).split(b'\0')
rows = []
for entry in entries:
    if not entry:
        continue
    header, path = entry.split(b'\t', 1)
    mode, oid, stage = header.split()
    assert stage == b'0', 'Unmerged entry'
    assert mode in (b'100644', b'100755'), 'Review symlink/submodule before committing'
    size = int(subprocess.check_output(['git', 'cat-file', '-s', oid.decode()]))
    rows.append((size, os.fsdecode(path)))
assert all(size <= 50_000_000 for size, _ in rows), 'Oversized staged file; add an exact .gitignore path and unstage it'
print('Files:', len(rows), 'Staged bytes:', sum(size for size, _ in rows))
for size, path in sorted(rows, reverse=True)[:10]:
    print(size, path)
SIZE_CHECK
git diff --cached --check
git count-objects -vH
```

`.gitignore` cannot implement a dynamic file-size predicate. All current >50,000,000-byte files are ignored by model/environment rules; repeat the size gate for future imports. Do not force-add files. No automatic hook was added because only the requested new documentation/ignore files are authorized.

After scan review and successful size checks, use the exact requested message and trailer:

```sh
git -c core.hooksPath=/dev/null commit \
  -m 'Initial import: robotics experiments Oct–Dec 2026' \
  -m 'Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>'
git rev-parse HEAD
git status --short --branch
```

Hooks are disabled for this invocation so arbitrary inherited hooks cannot perform extra actions. Author identity must already be configured; if missing, stop rather than inventing an email or changing global configuration. The co-author email above is explicitly owner-requested attribution, not a discovered private address. Do not configure a remote or push.
