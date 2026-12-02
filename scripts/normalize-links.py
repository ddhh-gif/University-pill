#!/usr/bin/env python3
"""把 Markdown 里“相对于笔记文件”的图片路径改成“相对于 content 根”的路径。

Quartz 的 CrawlLinks(shortest) 会把图片路径当成相对仓库根来兜底，
像 ![](image.png)、![](assets/foo.png) 这种写在笔记旁边的相对路径会 404。
这里按笔记所在目录补全前缀，改完后 Quartz 能正确生成相对 URL。
"""
import pathlib
import posixpath
import re
import sys
import urllib.parse

# Markdown 图片语法
IMG = re.compile(r"(!\[[^\]]*\]\()([^)\n]+)(\))")
# Obsidian 嵌入；只有带目录的相对路径需要处理（OFM 会误当成仓库根路径）
EMBED = re.compile(r"(!\[\[)([^\]|#]+)((?:[#|][^\]]*)?)(\]\])")
ASSET_EXT = {".png", ".jpg", ".jpeg", ".gif", ".svg", ".webp", ".pdf"}


def encode(path: str) -> str:
    # 空格/中文必须编码，否则 Markdown ![](...) 遇到空格会直接不解析
    return urllib.parse.quote(path, safe="/-._~")


def rewrite(url: str, base: str, root: pathlib.Path) -> str:
    url = url.strip()
    if url.startswith(("http://", "https://", "data:", "/", "#")):
        return url
    path, sep, anchor = url.partition("#")
    ext = posixpath.splitext(path)[1].lower()
    if ext not in ASSET_EXT:
        return url
    # 已经是相对 content 根的路径就不再重复加前缀
    if (root / urllib.parse.unquote(path)).is_file():
        return url
    joined = posixpath.normpath(posixpath.join(base, path))
    return encode(joined) + (sep + anchor)


def process(path: pathlib.Path, root: pathlib.Path) -> bool:
    rel = path.relative_to(root).as_posix()
    base = posixpath.dirname(rel)

    def repl(m: re.Match) -> str:
        return m.group(1) + rewrite(m.group(2), base, root) + m.group(3)

    def embed_repl(m: re.Match) -> str:
        target = m.group(2).strip()
        rest = m.group(3)
        # 带尺寸/锚点的嵌入不动；只修“笔记旁边”的带目录路径
        if rest or "/" not in target:
            return m.group(0)
        if (root / base / target).is_file():
            joined = posixpath.normpath(posixpath.join(base, target))
            return "![](" + encode(joined) + ")"
        return m.group(0)

    original = path.read_text(encoding="utf-8")
    text = EMBED.sub(embed_repl, original)
    new = IMG.sub(repl, text)
    if new != original:
        path.write_text(new, encoding="utf-8")
        return True
    return False


def main() -> int:
    if len(sys.argv) < 2:
        print("usage: normalize-links.py <dir>", file=sys.stderr)
        return 2

    root = pathlib.Path(sys.argv[1])
    changed = sum(process(p, root) for p in root.rglob("*.md"))
    print(f"normalized image links in {changed} file(s)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
