"""Carruseles de imágenes para TikTok (la música la pone TikTok con autoAddMusic).

Uso: python3 carrusel.py lote.json carpeta_salida
Cada post: {"id","mood","hook","quote","tip", ...}. Genera <id>-1.jpg (gancho), -2.jpg (frase), -3.jpg (consejo).
"""
import json, os, sys
from PIL import Image, ImageDraw, ImageFilter, ImageFont
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from gen import MOODS, background, wrap, W, H, LORA_I, POP_B

POP_M = "/usr/share/fonts/truetype/google-fonts/Poppins-Medium.ttf"


def text_block(img, lines, font, cy, color=(255, 250, 246), spacing=1.32, shadow=True):
    d = ImageDraw.Draw(img)
    lh = font.size * spacing
    y0 = cy - lh * len(lines) / 2
    sh = Image.new("RGBA", (W, H), (0, 0, 0, 0)); sd = ImageDraw.Draw(sh)
    tx = Image.new("RGBA", (W, H), (0, 0, 0, 0)); td = ImageDraw.Draw(tx)
    for i, ln in enumerate(lines):
        tw = d.textlength(ln, font=font)
        if shadow: sd.text(((W - tw) / 2, y0 + i * lh + 4), ln, font=font, fill=(0, 0, 0, 170))
        td.text(((W - tw) / 2, y0 + i * lh), ln, font=font, fill=color + (255,))
    out = Image.alpha_composite(img.convert("RGBA"), sh.filter(ImageFilter.GaussianBlur(10)))
    return Image.alpha_composite(out, tx), (y0, y0 + lh * len(lines))


def scrim(img, top, bottom):
    sc = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    ImageDraw.Draw(sc).rectangle([60, top - 70, W - 60, bottom + 50], fill=(10, 0, 15, 100))
    return Image.alpha_composite(img.convert("RGBA"), sc.filter(ImageFilter.GaussianBlur(90)))


def footer(img, txt):
    f = ImageFont.truetype(POP_M, 42)
    d = ImageDraw.Draw(img)
    tw = d.textlength(txt, font=f)
    d.text(((W - tw) / 2, H - 330), txt, font=f, fill=(255, 255, 255, 200))
    return img


def make(post, outdir, seed):
    m = MOODS[post["mood"]]
    bg = background(seed, m)
    d0 = ImageDraw.Draw(bg)
    paths = []
    # 1. gancho grande
    fh = ImageFont.truetype(POP_B, 82)
    hl = post["hook"].split("|")
    img = scrim(bg, H / 2 - 120, H / 2 + 120)
    img, _ = text_block(img, hl, fh, H / 2 - 40)
    img = footer(img, "Desliza  >>")
    paths.append(img)
    # 2. frase
    fq = ImageFont.truetype(LORA_I, 84 if len(post["quote"]) < 95 else 74)
    ql = wrap(d0, post["quote"], fq, 860)
    lh = fq.size * 1.32
    img = scrim(bg, H / 2 - lh * len(ql) / 2, H / 2 + lh * len(ql) / 2)
    img, _ = text_block(img, ql, fq, H / 2)
    paths.append(img)
    # 3. consejo + llamada a la acción
    ft = ImageFont.truetype(POP_M, 60)
    tl = wrap(d0, post["tip"], ft, 860)
    lh = ft.size * 1.32
    img = scrim(bg, H / 2 - lh * len(tl) / 2 - 90, H / 2 + lh * len(tl) / 2)
    lab = ImageFont.truetype(POP_B, 40)
    img, _ = text_block(img, ["CONSEJO"], lab, H / 2 - lh * len(tl) / 2 - 70, color=(255, 205, 170))
    img, _ = text_block(img, tl, ft, H / 2 + 10)
    img = footer(img, "Guárdalo para cuando lo necesites")
    paths.append(img)
    out = []
    for i, im in enumerate(paths, 1):
        p = os.path.join(outdir, f"{post['id']}-{i}.jpg")
        im.convert("RGB").save(p, quality=92)
        out.append(p)
    return out


if __name__ == "__main__":
    posts = json.load(open(sys.argv[1], encoding="utf-8"))
    out = sys.argv[2]; os.makedirs(out, exist_ok=True)
    for i, p in enumerate(posts):
        print(make(p, out, sum(ord(c) for c in p["id"]) * 7 + i))
