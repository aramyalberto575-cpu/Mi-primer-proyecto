"""Generador de videos de frases para TikTok.

Uso:  python3 gen.py posts.json carpeta_salida
posts.json: lista de objetos {"id", "mood", "hook", "quote", "caption"}
mood: "calido" | "noche" | "rosa" | "aurora" | "esperanza"
Cada post genera <id>.mp4 (1080x1920, 10 s, 30 fps, musica original).
"""
import json, os, random, subprocess, sys
import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

W, H, FPS, DUR = 1080, 1920, 30, 10
FONTS = "/usr/share/fonts/truetype/google-fonts/"
LORA_I = FONTS + "Lora-Italic-Variable.ttf"
POP_B = FONTS + "Poppins-Bold.ttf"

MOODS = {
    "calido":    dict(kind="bokeh",  top=(60, 25, 60), bottom=(150, 60, 50), dim=0.78,
                      pal=[(255, 140, 80), (240, 90, 120), (255, 200, 120), (150, 60, 140)], music="mayor"),
    "esperanza": dict(kind="aurora", top=(10, 20, 40), bottom=(40, 30, 70), dim=0.9,
                      pal=[(80, 170, 220), (230, 170, 90), (200, 110, 180)], music="mayor"),
    "rosa":      dict(kind="bokeh",  top=(30, 10, 40), bottom=(70, 20, 55), dim=0.82,
                      pal=[(200, 80, 150), (240, 150, 120), (120, 70, 200), (255, 200, 170)], music="menor"),
    "noche":     dict(kind="aurora", top=(10, 8, 28), bottom=(40, 12, 50), dim=0.88,
                      pal=[(90, 110, 230), (190, 70, 190), (240, 100, 140)], music="menor"),
    "aurora":    dict(kind="aurora", top=(6, 14, 24), bottom=(14, 30, 40), dim=0.9,
                      pal=[(40, 160, 150), (70, 110, 220), (150, 90, 200)], music="menor"),
}
CHORDS = {
    "menor": [[220.0, 261.63, 329.63], [174.61, 220.0, 261.63], [196.0, 261.63, 329.63], [196.0, 246.94, 293.66]],
    "mayor": [[261.63, 329.63, 392.0], [196.0, 246.94, 293.66], [220.0, 261.63, 329.63], [174.61, 220.0, 261.63]],
}


def grad(top, bottom):
    t = np.linspace(0, 1, H)[:, None, None]
    a = np.array(top)[None, None, :] * (1 - t) + np.array(bottom)[None, None, :] * t
    return np.repeat(a, W, axis=1).astype("float32")


def bokeh(seed, m):
    random.seed(seed)
    a = grad(m["top"], m["bottom"])
    layer = Image.new("RGB", (W, H)); d = ImageDraw.Draw(layer)
    for _ in range(6):
        x, y, r = random.uniform(-100, W + 100), random.uniform(0, H), random.uniform(250, 450)
        d.ellipse([x - r, y - r, x + r, y + r], fill=random.choice(m["pal"]))
    a += np.asarray(layer.filter(ImageFilter.GaussianBlur(180)), dtype="float32")
    lights = Image.new("RGB", (W, H)); d = ImageDraw.Draw(lights)
    for _ in range(45):
        r = random.uniform(15, 70); x, y = random.uniform(0, W), random.uniform(0, H)
        f = random.uniform(0.25, 0.7)
        d.ellipse([x - r, y - r, x + r, y + r], fill=tuple(int(v * f) for v in random.choice(m["pal"])))
    return a + np.asarray(lights.filter(ImageFilter.GaussianBlur(6)), dtype="float32") * 0.8


def aurora(seed, m):
    rng = np.random.default_rng(seed)
    a = grad(m["top"], m["bottom"])
    y, x = np.mgrid[0:H, 0:W].astype("float32")
    for c in m["pal"]:
        ph, fr, cy, amp = rng.uniform(0, 6), rng.uniform(1.2, 2.5), rng.uniform(0.2, 0.8) * H, rng.uniform(120, 260)
        center = cy + amp * np.sin(x / W * fr * np.pi + ph)
        a += np.exp(-((y - center) / rng.uniform(90, 170)) ** 2)[:, :, None] * np.array(c, dtype="float32") * 0.75
    return np.asarray(Image.fromarray(np.clip(a, 0, 255).astype("uint8")).filter(ImageFilter.GaussianBlur(30)), dtype="float32")


def background(seed, m):
    a = bokeh(seed, m) if m["kind"] == "bokeh" else aurora(seed, m)
    yy, xx = np.ogrid[:H, :W]
    dist = np.sqrt(((xx - W / 2) / (W / 2)) ** 2 + ((yy - H / 2) / (H / 2)) ** 2)
    a = a * (1 - 0.55 * np.clip(dist - 0.35, 0, 1))[:, :, None] * m["dim"]
    a += np.random.default_rng(seed).normal(0, 5, (H, W))[:, :, None]
    return Image.fromarray(np.clip(a, 0, 255).astype("uint8"))


def wrap(d, text, f, maxw):
    lines, cur = [], ""
    for w in text.split():
        t = (cur + " " + w).strip()
        if d.textlength(t, font=f) <= maxw: cur = t
        else: lines.append(cur); cur = w
    if cur: lines.append(cur)
    return lines


def ease(t):
    t = max(0.0, min(1.0, t)); return 1 - (1 - t) ** 3


def make(post, outdir, seed):
    m = MOODS[post["mood"]]
    bg = background(seed, m)
    d0 = ImageDraw.Draw(bg)
    size = 84 if len(post["quote"]) < 95 else 74
    fq = ImageFont.truetype(LORA_I, size)
    lines = wrap(d0, post["quote"], fq, 860)
    lh = size * 1.35
    y0 = H / 2 - lh * len(lines) / 2 + 40
    sc = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    ImageDraw.Draw(sc).rectangle([60, y0 - 60, W - 60, y0 + lh * len(lines) + 40], fill=(10, 0, 15, 95))
    base = Image.alpha_composite(bg.convert("RGBA"), sc.filter(ImageFilter.GaussianBlur(90))).convert("RGB")

    fh = ImageFont.truetype(POP_B, 50)
    hl = post["hook"].split("|") if "|" in post["hook"] else wrap(d0, post["hook"], fh, 820)
    hw = [d0.textlength(l, font=fh) for l in hl]
    hlh = 50 * 1.3

    def hook(img, alpha):
        layer = Image.new("RGBA", (W, H), (0, 0, 0, 0)); ld = ImageDraw.Draw(layer)
        bw = max(hw) + 80; hy = 360
        ld.rounded_rectangle([(W - bw) / 2, hy - 30, (W + bw) / 2, hy + hlh * len(hl) + 20], 36,
                             fill=(255, 255, 255, int(alpha * 0.92)))
        for i, l in enumerate(hl):
            ld.text(((W - hw[i]) / 2, hy + i * hlh), l, font=fh, fill=(30, 12, 40, alpha))
        return Image.alpha_composite(img.convert("RGBA"), layer)

    def quote(img, alphas):
        sh = Image.new("RGBA", (W, H), (0, 0, 0, 0)); sd = ImageDraw.Draw(sh)
        tx = Image.new("RGBA", (W, H), (0, 0, 0, 0)); td = ImageDraw.Draw(tx)
        for i, ln in enumerate(lines):
            a = int(255 * alphas[i])
            if a <= 0: continue
            tw = td.textlength(ln, font=fq)
            sd.text(((W - tw) / 2, y0 + i * lh + 4), ln, font=fq, fill=(0, 0, 0, int(a * 0.65)))
            td.text(((W - tw) / 2, y0 + i * lh), ln, font=fq, fill=(255, 250, 246, a))
        img = Image.alpha_composite(img, sh.filter(ImageFilter.GaussianBlur(10)))
        return Image.alpha_composite(img, tx).convert("RGB")

    tmp = os.path.join(outdir, post["id"] + ".tmp.mp4")
    p = subprocess.Popen(["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}",
                          "-r", str(FPS), "-i", "-", "-c:v", "libx264", "-crf", "20", "-preset", "veryfast",
                          "-pix_fmt", "yuv420p", tmp], stdin=subprocess.PIPE)
    step = 0.6 if len(lines) <= 5 else 0.45
    for i in range(FPS * DUR):
        t = i / FPS
        z = 1 + 0.04 * t / DUR
        fr = base.resize((int(W * z), int(H * z)), Image.BILINEAR)
        ox, oy = (fr.width - W) // 2, (fr.height - H) // 2
        fr = hook(fr.crop((ox, oy, ox + W, oy + H)), int(255 * ease(t / 0.4)))
        p.stdin.write(quote(fr, [ease((t - 1.2 - k * step) / 0.6) for k in range(len(lines))]).tobytes())
    p.stdin.close()
    assert p.wait() == 0

    parts = []
    for ci, ch in enumerate(CHORDS[m["music"]]):
        st = ci * 2.5
        for f in ch:
            parts.append(f"between(t,{st},{st+3.2})*0.12*sin(2*PI*{f}*t)*exp(-0.9*(t-{st}))")
            parts.append(f"between(t,{st},{st+3.2})*0.04*sin(2*PI*{f*2}*t)*exp(-1.6*(t-{st}))")
    aud = os.path.join(outdir, post["id"] + ".m4a")
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-f", "lavfi", "-i", f"aevalsrc='{'+'.join(parts)}':s=44100:d={DUR}",
                    "-af", f"aecho=0.8:0.7:120|260:0.35|0.2,lowpass=f=3500,afade=t=in:d=0.3,afade=t=out:st={DUR-1.2}:d=1.2,volume=2.2",
                    "-c:a", "aac", "-b:a", "160k", aud], check=True)
    final = os.path.join(outdir, post["id"] + ".mp4")
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", tmp, "-i", aud, "-map", "0:v", "-map", "1:a",
                    "-c", "copy", "-shortest", "-movflags", "+faststart", final + ".part.mp4"], check=True)
    os.replace(final + ".part.mp4", final)
    os.remove(tmp); os.remove(aud)
    return final


if __name__ == "__main__":
    posts = json.load(open(sys.argv[1], encoding="utf-8"))
    out = sys.argv[2]; os.makedirs(out, exist_ok=True)
    for i, p in enumerate(posts):
        seed = sum(ord(c) for c in p["id"]) * 7 + i
        print(make(p, out, seed), flush=True)
