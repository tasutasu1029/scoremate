#!/usr/bin/env python3
"""add.html が作った暗号化ファイル（.sealed.json）をサイトに組み込む。
使い方: python3 tools/add_score.py 曲名.sealed.json [サイトのフォルダ]"""
import hashlib, json, pathlib, re, sys

d = json.load(open(sys.argv[1]))
site = pathlib.Path(sys.argv[2]) if len(sys.argv) > 2 else pathlib.Path(__file__).resolve().parent.parent
href = d["href"]
assert d["format"] == "scoremate-sealed-1" and re.fullmatch(r"score-\d+\.html", href), "ファイルの形式が違います"
assert all(re.fullmatch(r"[A-Za-z0-9+/=]+", d[k]) for k in ("score", "list")), "暗号データが壊れています"
assert not (site / href).exists(), f"{href} はすでにあります"


def sub1(pattern, repl, text):
    text, n = re.subn(pattern, lambda m: repl, text)
    assert n == 1, pattern
    return text


# 番号が一番大きい楽譜のページをひな型にする
last = max(site.glob("score-*.html"), key=lambda p: int(re.search(r"\d+", p.name)[0]))
page = sub1(r'SiteLib\.open\("[^"]+"\)', f'SiteLib.open("{d["score"]}")', last.read_text())
# 「3拍に5つ」のように、連符が何個分の長さかを楽譜データで指定できるようにする
if "tupletNormal" not in page:
    page = sub1(r"t \* normalNotes\(tu\) / tu", "t * (d.tupletNormal || normalNotes(tu)) / tu", page)
    page = sub1(r"\$\{tu\}:\$\{normalNotes\(tu\)\}", "${tu}:${d.tupletNormal || normalNotes(tu)}", page)
index = sub1(r'const LIST = "[^"]+"', f'const LIST = "{d["list"]}"', (site / "index.html").read_text())
sw = sub1(r'"\];\nconst CDN', f'", "{href}"];\nconst CDN', (site / "sw.js").read_text())
sw = sub1(r'VERSION = "\w+"', f'VERSION = "{hashlib.sha256((index + page).encode()).hexdigest()[:12]}"', sw)

(site / href).write_text(page)
(site / "index.html").write_text(index)
(site / "sw.js").write_text(sw)
print(f"{href} を追加しました")
