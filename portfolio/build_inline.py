#!/usr/bin/env python3
"""Build the self-contained Wildling portfolio page.

index.src.html references pictures as media/...; this script compresses every picture the page uses into WebP,
embeds each one once as a data URI and writes index.html. Pictures then need no network request, so the page
still shows them on a poor connection. The recorded clips (media/*.mp4) stay as separate files and show their
embedded poster frame until they load.

Usage (from the portfolio/ folder):  python3 build_inline.py
"""
import base64, io, json, re
from pathlib import Path
from PIL import Image

HERE = Path(__file__).resolve().parent
SRC = HERE / "index.src.html"
OUT = HERE / "index.html"
EXTRA = [f"media/{n}.jpg" for n in ("stroke", "feast", "ball", "water", "scare")]  # posters chosen in script


def to_webp(path: Path, width: int, quality: int) -> bytes:
    im = Image.open(path)
    im = im.convert("RGBA") if im.mode in ("RGBA", "LA", "P") else im.convert("RGB")
    if im.width > width:
        im = im.resize((width, round(im.height * width / im.width)), Image.LANCZOS)
    buf = io.BytesIO()
    im.save(buf, "WEBP", quality=quality, method=6)
    return buf.getvalue()


def data_uri(b: bytes) -> str:
    return "data:image/webp;base64," + base64.b64encode(b).decode()


def main():
    html = SRC.read_text(encoding="utf-8")
    used = set(re.findall(r"media/[A-Za-z0-9_\-]+\.(?:jpg|png|webp)", html)) | set(EXTRA)
    img_map, total = {}, 0
    for rel in sorted(used):
        p = HERE / rel
        width = 1600 if "banner" in rel else 1000
        b = to_webp(p, width, 74)
        total += len(b)
        img_map[rel] = data_uri(b)

    html = html.replace('src="media/', 'data-s="media/')
    html = re.sub(r'style="background:url\((media/[^)]+)\) center/cover"', r'data-bg="\1" style="background:center/cover"', html)
    leftover = re.findall(r'(?:src|href)="media/[^"]+\.(?:jpg|png|webp)', html)
    assert not leftover, leftover

    resolver = (
        "<script>window.IMG_MAP=" + json.dumps(img_map, separators=(",", ":")) + ";"
        "window.U=function(p){return IMG_MAP[p]||p};"
        "(function(){function fix(n){if(n.nodeType!==1)return;var a=[];if(n.matches&&n.matches('[data-s],[data-bg]'))a.push(n);"
        "if(n.querySelectorAll)a=a.concat([].slice.call(n.querySelectorAll('[data-s],[data-bg]')));"
        "a.forEach(function(e){if(e.dataset.s&&!e.getAttribute('src'))e.src=U(e.dataset.s);"
        "if(e.dataset.bg&&!e.dataset.done){e.dataset.done=1;e.style.backgroundImage='url('+U(e.dataset.bg)+')'}})}"
        "new MutationObserver(function(ms){ms.forEach(function(m){m.addedNodes.forEach(fix)})}).observe(document.documentElement,{childList:true,subtree:true});"
        "document.addEventListener('DOMContentLoaded',function(){fix(document.body)})})();</script>\n"
    )
    html = html.replace("<body>", "<body>\n" + resolver, 1)
    OUT.write_text(html, encoding="utf-8")
    print(f"{len(img_map)} images, {total/1024:.0f} KB compressed, index.html {OUT.stat().st_size/1024:.0f} KB")


if __name__ == "__main__":
    main()
