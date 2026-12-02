#!/usr/bin/env python3
r"""把 Obsidian 公式写法规范成 Quartz(remark-math) 能正确解析的形式。

处理内容：
  \\[ ... \\]  ->  \\n$$\\n...\\n$$\\n   （行间公式，闭定界符独占一行）
  \\( ... \\)  ->  $...$                （行内公式）
  已存在的 $$...$$ 若闭定界符不在行首，也重排成合法块
  公式内部多余的 \\( \\) \\[ \\] 直接删掉（常见于 $\(E(X)\)$ 这种写法）
  代码块 / 行内代码里的内容不动

注意：remark-math 要求行间公式的闭合 $$ 位于行首，所以必须重排。
"""
import pathlib
import re
import sys

PLACEHOLDER = re.compile(r"\x00C(\d+)\x00")
FENCED = re.compile(r"(?ms)^[ \t]*(```|~~~).*?^[ \t]*\1[ \t]*$")
INLINE_CODE = re.compile(r"(`+)(.+?)\1")
REDUNDANT = re.compile(r"(?<!\\)\\[()\[\]]")


def find_unescaped(text: str, start: int, token: str) -> int:
    """从 start 起找未被奇数个反斜杠转义的 token，找不到返回 -1。"""
    i = start
    while True:
        j = text.find(token, i)
        if j == -1:
            return -1
        k = j - 1
        slashes = 0
        while k >= 0 and text[k] == "\\":
            slashes += 1
            k -= 1
        if slashes % 2 == 0:
            return j
        i = j + 1


def strip_redundant(content: str) -> str:
    # 只删单个反斜杠的定界符，保护 \\[2pt] 这类行距
    return REDUNDANT.sub("", content)


def protect_code(text: str):
    stores = []

    def stash(m):
        stores.append(m.group(0))
        return f"\x00C{len(stores) - 1}\x00"

    text = FENCED.sub(stash, text)
    text = INLINE_CODE.sub(stash, text)
    return text, stores


def restore_code(text: str, stores) -> str:
    return PLACEHOLDER.sub(lambda m: stores[int(m.group(1))], text)


def display(content: str) -> str:
    return "\n$$\n" + strip_redundant(content).strip("\n") + "\n$$\n"


def math_normalize(text: str) -> str:
    out = []
    i = 0
    n = len(text)
    while i < n:
        c = text[i]

        if c == "\\" and i + 1 < n:
            nxt = text[i + 1]
            if nxt == "[":
                j = find_unescaped(text, i + 2, "\\]")
                if j == -1:
                    out.append(text[i:])
                    break
                out.append(display(text[i + 2 : j]))
                i = j + 2
                continue
            if nxt == "(":
                j = find_unescaped(text, i + 2, "\\)")
                if j == -1:
                    out.append(text[i:])
                    break
                out.append("$" + strip_redundant(text[i + 2 : j]) + "$")
                i = j + 2
                continue
            if nxt == "$":
                out.append("\\$")
                i += 2
                continue
            out.append(c)
            i += 1
            continue

        if c == "$":
            if i + 1 < n and text[i + 1] == "$":
                j = find_unescaped(text, i + 2, "$$")
                if j == -1:
                    out.append(text[i:])
                    break
                out.append(display(text[i + 2 : j]))
                i = j + 2
                continue
            # 行内 $
            j = i + 1
            while j < n:
                if text[j] == "\\":
                    j += 2
                    continue
                if text[j] == "$":
                    break
                j += 1
            if j >= n:
                out.append(text[i:])
                break
            out.append("$" + strip_redundant(text[i + 1 : j]) + "$")
            i = j + 1
            continue

        out.append(c)
        i += 1

    return "".join(out)


def normalize(text: str) -> str:
    text = text.replace("\u2011", "-")  # 非断字连字符，KaTeX 无字形
    protected, stores = protect_code(text)
    return restore_code(math_normalize(protected), stores)


def main() -> int:
    if len(sys.argv) < 2:
        print("usage: normalize-math.py <dir>", file=sys.stderr)
        return 2

    root = pathlib.Path(sys.argv[1])
    changed = 0
    for path in root.rglob("*.md"):
        text = path.read_text(encoding="utf-8")
        new = normalize(text)
        if new != text:
            path.write_text(new, encoding="utf-8")
            changed += 1

    print(f"normalized math in {changed} file(s)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
