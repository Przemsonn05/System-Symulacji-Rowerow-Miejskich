"""Markdown -> samodzielny HTML (obrazy wbudowane, jasny styl, gotowy do druku / zapisu jako PDF).

    python tools/md_to_html.py RAPORT_KONCOWY.md docs/biznes/RAPORT_BIZNESOWY.md --out dist/raport

Linki miedzy raportami (.md) zamieniane sa na .html, wiec pliki dzialaja po rozpakowaniu zipa bez internetu.
"""

import argparse
import base64
import html
import mimetypes
import re
from pathlib import Path

import mistune

CSS = """
body { font-family: 'Segoe UI', Arial, sans-serif; max-width: 980px; margin: 32px auto; padding: 0 24px;
       color: #191919; background: #fff; line-height: 1.55; font-size: 15px; }
h1 { font-size: 28px; border-bottom: 3px solid #257de0; padding-bottom: 8px; }
h2 { font-size: 22px; margin-top: 36px; border-bottom: 1px solid #e6e6e6; padding-bottom: 4px; }
h3 { font-size: 18px; margin-top: 28px; }
table { border-collapse: collapse; margin: 12px 0 18px; font-size: 14px; width: 100%; }
th, td { border: 1px solid #d9d9d9; padding: 6px 9px; text-align: left; vertical-align: top; }
th { background: #f3f5f8; }
tr:nth-child(even) td { background: #fafafa; }
code { background: #f3f3f3; padding: 1px 4px; border-radius: 3px; font-size: 13px; }
pre { background: #f6f8fa; padding: 12px; overflow-x: auto; border-radius: 4px; }
pre code { background: none; padding: 0; }
img { max-width: 100%; display: block; margin: 12px auto; }
blockquote { border-left: 4px solid #257de0; margin: 16px 0; padding: 6px 16px; background: #f3f8fe; }
a { color: #1769c2; }
@media print { body { margin: 0; max-width: none; } h2 { page-break-after: avoid; } img, table { page-break-inside: avoid; } }
"""


def _embed_images(text, base):
    def repl(m):
        alt, src = m.group(1), m.group(2)
        if src.startswith(("http://", "https://", "data:")):
            return m.group(0)
        p = (base / src).resolve()
        if not p.exists():
            return m.group(0)
        mime = mimetypes.guess_type(p.name)[0] or "image/png"
        data = base64.b64encode(p.read_bytes()).decode("ascii")
        return f"![{alt}](data:{mime};base64,{data})"

    return re.sub(r"!\[([^\]]*)\]\(([^)\s]+)\)", repl, text)


def convert(md_path, out_dir, names):
    md_path = Path(md_path)
    text = _embed_images(md_path.read_text(encoding="utf-8"), md_path.parent)
    # linki do innych konwertowanych raportow -> .html w tym samym folderze
    for src, dst in names.items():
        text = re.sub(r"\]\(([^)]*?)" + re.escape(src.name) + r"(#[^)]*)?\)", lambda m: f"]({dst}{m.group(2) or ''})", text)
    body = mistune.html(text) if hasattr(mistune, "html") else mistune.markdown(text)
    title = next((ln.lstrip("# ").strip() for ln in text.splitlines() if ln.startswith("# ")), md_path.stem)
    page = (f"<!DOCTYPE html>\n<html lang=\"pl\"><head><meta charset=\"utf-8\"><title>{html.escape(title)}</title>"
            f"<style>{CSS}</style></head><body>\n{body}\n</body></html>\n")
    out = Path(out_dir) / names[md_path]
    out.write_text(page, encoding="utf-8")
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("files", nargs="+")
    ap.add_argument("--out", default="dist")
    args = ap.parse_args()
    Path(args.out).mkdir(parents=True, exist_ok=True)
    names = {Path(f): Path(f).stem + ".html" for f in args.files}
    for f in args.files:
        print("->", convert(f, args.out, names))


if __name__ == "__main__":
    main()
