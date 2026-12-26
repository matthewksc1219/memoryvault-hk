#!/usr/bin/env python3
"""Generate original MemoryVault HK icons (house + photo mountain + sun)."""
from PIL import Image, ImageDraw
from pathlib import Path
OUT = Path(__file__).resolve().parent.parent / "static" / "icons"
OUT.mkdir(parents=True, exist_ok=True)
def draw(size):
    im = Image.new("RGBA", (size, size), (15, 81, 50, 255)); d = ImageDraw.Draw(im); s = size / 512
    # warm rounded inner panel
    d.rounded_rectangle([56*s, 96*s, 456*s, 440*s], radius=48*s, fill=(255, 250, 242, 255))
    # roof
    d.polygon([(36*s, 190*s), (256*s, 52*s), (476*s, 190*s), (424*s, 190*s), (256*s, 96*s), (88*s, 190*s)], fill=(232, 163, 61, 255))
    # sun + mountains (photo scene inside the house)
    d.ellipse([316*s, 196*s, 392*s, 272*s], fill=(232, 163, 61, 255))
    d.polygon([(96*s, 404*s), (216*s, 252*s), (300*s, 404*s)], fill=(15, 81, 50, 255))
    d.polygon([(216*s, 404*s), (336*s, 284*s), (424*s, 404*s)], fill=(46, 158, 99, 255))
    return im
for size, name in [(512, "icon-512.png"), (192, "icon-192.png"), (64, "favicon.png")]:
    draw(size).save(OUT / name)
svg = '''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 512 512"><rect width="512" height="512" rx="96" fill="#0f5132"/><rect x="56" y="96" width="400" height="344" rx="48" fill="#fffaf2"/><path d="M36 190 L256 52 L476 190 L424 190 L256 96 L88 190 Z" fill="#e8a33d"/><circle cx="354" cy="234" r="38" fill="#e8a33d"/><path d="M96 404 L216 252 L300 404 Z" fill="#0f5132"/><path d="M216 404 L336 284 L424 404 Z" fill="#2e9e63"/></svg>'''
(OUT / "icon.svg").write_text(svg)
print("icons written to", OUT)
