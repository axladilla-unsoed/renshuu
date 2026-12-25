#!/usr/bin/env bash
# Terbitkan versi publik ke branch `public` (orphan, tanpa riwayat main) lalu push ke remote GitHub.
# Isi: sumber (src, tools, data, assets, server, DESIGN.md), aplikasi jadi di docs/ (salinan dist/),
# README.md, LICENSE, .gitignore dari public-files/. Yang tidak disebut di sini tidak pernah ikut.
set -euo pipefail
ROOT="$(git rev-parse --show-toplevel)"; cd "$ROOT"
REMOTE="${REMOTE:-github}"
INCLUDE=(src tools data assets server DESIGN.md)
FORBIDDEN='^(PRD\.md|SPEC\.md|tambahan\.txt|README-DEPLOY\.md|deploy/|sketches/|review/|public-files/)'

[ -z "$(git status --porcelain)" ] || { echo "Ada perubahan yang belum di-commit. Commit dulu."; exit 1; }
SHA="$(git rev-parse --short main)"

WT="$(mktemp -d)"
cleanup(){ git worktree remove --force "$WT" >/dev/null 2>&1 || true; rm -rf "$WT"; }
trap cleanup EXIT

git fetch -q "$REMOTE" public 2>/dev/null || true
if git show-ref -q --verify refs/heads/public; then
  git worktree add -q "$WT" public
elif git show-ref -q --verify "refs/remotes/$REMOTE/public"; then
  git worktree add -q -b public "$WT" "$REMOTE/public"
else
  git worktree add -q --detach "$WT" && git -C "$WT" checkout -q --orphan public
fi

git -C "$WT" rm -rqf --ignore-unmatch . >/dev/null
git -C "$WT" clean -fdqx
git archive main "${INCLUDE[@]}" | tar -x -C "$WT"
mkdir -p "$WT/docs"
git archive main:dist | tar -x -C "$WT/docs"
touch "$WT/docs/.nojekyll"
git show main:public-files/README.md  > "$WT/README.md"
git show main:public-files/LICENSE    > "$WT/LICENSE"
git show main:public-files/gitignore  > "$WT/.gitignore"

git -C "$WT" add -A
if git -C "$WT" ls-files | grep -E "$FORBIDDEN"; then echo "Berkas terlarang ikut, dibatalkan."; exit 1; fi
if git -C "$WT" diff --cached --quiet 2>/dev/null && git -C "$WT" rev-parse -q --verify HEAD >/dev/null; then
  echo "Tidak ada perubahan untuk diterbitkan."; exit 0
fi
git -C "$WT" commit -qm "Publikasi dari main $SHA"
git push -q "$REMOTE" public:public
echo "Terbit: $(git rev-parse --short public) dari main $SHA ke $REMOTE/public"
