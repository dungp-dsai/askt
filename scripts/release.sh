#!/usr/bin/env bash
# Bump pyproject.toml version, commit, tag, and push (tag drives CD).
# Usage: ./scripts/release.sh 0.1.1
set -euo pipefail

VERSION="${1:-}"
if [[ ! "$VERSION" =~ ^[0-9]+\.[0-9]+\.[0-9]+([.-][0-9A-Za-z.]+)?$ ]]; then
  echo "Usage: $0 X.Y.Z" >&2
  exit 2
fi

ROOT="$(cd "$(dirname "$0")/.." && pwd)"
cd "$ROOT"

if [[ -n "$(git status --porcelain)" ]]; then
  echo "Working tree is dirty; commit or stash first." >&2
  exit 1
fi

if git rev-parse "v${VERSION}" >/dev/null 2>&1; then
  echo "Tag v${VERSION} already exists locally." >&2
  exit 1
fi

VERSION="$VERSION" python - <<'PY'
import os, pathlib, re

version = os.environ["VERSION"]
path = pathlib.Path("pyproject.toml")
text = path.read_text(encoding="utf-8")
new, n = re.subn(
    r'(?m)^(version\s*=\s*")[^"]*(")',
    rf'\g<1>{version}\2',
    text,
    count=1,
)
if n != 1:
    raise SystemExit("Could not update project.version in pyproject.toml")
path.write_text(new, encoding="utf-8")
print(f"pyproject.toml -> {version}")
PY

git add pyproject.toml
git commit -m "chore: release v${VERSION}"
git tag "v${VERSION}"
git push origin HEAD
git push origin "v${VERSION}"
echo "Pushed v${VERSION}. Watch Actions → Release."
