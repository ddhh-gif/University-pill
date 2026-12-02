#!/usr/bin/env python3
"""把 Obsidian 的 \\( \\) / \\[ \\] 公式定界符统一成 $ / $$。

Quartz 的 remark-math 只识别 $...$ 和 $$...$$，不识别 \\( \\) / \\[ \\]。
负向后顾 (?<!\\\\) 用来保护 \\\\[2pt] 这类行距写法，不会误伤。
"""
import pathlib
import re
import sys

PAIRS = [
    (re.compile(r"(?<!\\)\\\["), "$$"),
    (re.compile(r"(?<!\\)\\\]"), "$$"),
    (re.compile(r"(?<!\\)\\\("), "$"),
    (re.compile(r"(?<!\\)\\\)"), "$"),
]


def main() -> int:
    if len(sys.argv) < 2:
        print("usage: normalize-math.py <dir>", file=sys.stderr)
        return 2

    root = pathlib.Path(sys.argv[1])
    changed = 0
    for path in root.rglob("*.md"):
        text = path.read_text(encoding="utf-8")
        new = text
        for pattern, repl in PAIRS:
            new = pattern.sub(repl, new)
        if new != text:
            path.write_text(new, encoding="utf-8")
            changed += 1

    print(f"normalized math delimiters in {changed} file(s)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
