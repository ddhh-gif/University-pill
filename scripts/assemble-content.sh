#!/usr/bin/env bash
set -euo pipefail

ROOT="$(cd "$(dirname "$0")/.." && pwd)"
OUT="$ROOT/content"

rm -rf "$OUT"
mkdir -p "$OUT"

# 只收录笔记目录里的 Markdown 和被引用的图片，PDF/音频/课件一律不碰。
DIRS=(
  "概率论/考点整理"
  "电工/01 笔记"
  "电工/02 错题与作业"
  "电工/05 真题与复习"
  "马原/01_核心笔记"
  "马原/03_题库与试题"
  "大物/02_笔记总结与错题"
)

for d in "${DIRS[@]}"; do
  if [ ! -d "$ROOT/$d" ]; then
    echo "skip (missing): $d"
    continue
  fi
  mkdir -p "$OUT/$d"
  rsync -a --prune-empty-dirs \
    --include='*/' \
    --include='*.md' \
    --include='*.png' \
    --include='*.jpg' \
    --include='*.jpeg' \
    --include='*.gif' \
    --include='*.svg' \
    --include='*.webp' \
    --exclude='*' \
    "$ROOT/$d/" "$OUT/$d/"
done

# 站点首页
cp "$ROOT/config/index.md" "$OUT/index.md"

# 清理 Obsidian 内部文件与敏感文件
find "$OUT" -type d -name '.obsidian' -prune -exec rm -rf {} + 2>/dev/null || true
find "$OUT" -type f \( -name 'AGENTS.md' -o -name 'workspace.json' -o -name 'workspace-mobile.json' \) -delete 2>/dev/null || true

echo "content ready: $(find "$OUT" -type f | wc -l) files"
