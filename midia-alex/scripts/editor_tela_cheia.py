# Editor tela cheia Alex Tailândia (reconstruído)
import json, os, sys, subprocess, glob
from multiprocessing import Pool
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter, ImageEnhance
W, H, FPS = 1080, 1920, 30
A = "/tmp/claude-0/w/"
FB = "/usr/share/fonts/opentype/inter/InterDisplay-Black.otf"
FL = "/usr/share/fonts/opentype/inter/InterDisplay-Light.otf"
ANTON = A + "Anton.ttf"
YEL = (247, 209, 21); NAVY = (7, 16, 46); WHITE = (255, 255, 255); BLUE = (28, 59, 149); GREEN = (11, 125, 59)
_f = {}
def font(p, s):
    k = (p, s)
    if k not in _f: _f[k] = ImageFont.truetype(p, s)
    return _f[k]
def clamp(x, a=0, b=1): return max(a, min(b, x))
def ease_out(p): return 1 - (1 - p) ** 3
def ease_back(p): c = 1.7; return 1 + (c + 1) * (p - 1) ** 3 + c * (p - 1) ** 2
def shadow(lay, blur=8, off=6, op=0.55):
    sh = Image.new("RGBA", (lay.size[0] + 60, lay.size[1] + 60), (0, 0, 0, 0)); a = np.array(lay); z = np.zeros_like(a); z[..., 3] = (a[..., 3] * op).astype(np.uint8)
    sh.alpha_composite(Image.fromarray(z), (30, 30 + off)); sh = sh.filter(ImageFilter.GaussianBlur(blur)); sh.alpha_composite(lay, (30, 30)); return sh
def paste(base, lay, x, y):
    x, y = int(x), int(y); x0, y0 = max(0, x), max(0, y); x1, y1 = min(base.size[0], x + lay.size[0]), min(base.size[1], y + lay.size[1])
    if x1 > x0 and y1 > y0: base.alpha_composite(lay.crop((x0 - x, y0 - y, x1 - x, y1 - y)), (x0, y0))
_logo = None
def logo():
    global _logo
    if _logo is None:
        lg = Image.open(A + "logo_crop.png").convert("RGBA"); lg = lg.resize((300, int(lg.size[1] * 300 / lg.size[0])), Image.LANCZOS)
        _logo = shadow(lg, 6, 4, 0.85)
    return _logo
def title_capa(blocks, gap=5):
    layers = []
    for bl in blocks:
        sz = bl["size"]
        while sz > 30 and max(font(FB, sz).getlength(l) + 1.1 * sz for l in bl["lines"]) > LAY.get("title_w", 1000): sz -= 2
        f = font(FB, sz); lh = int(sz * 1.28); pad = int(sz * 0.55)
        w = int(max(f.getlength(l) for l in bl["lines"])) + pad * 2; h = lh * len(bl["lines"]) + int(sz * 0.3)
        im = Image.new("RGBA", (w, h), (0, 0, 0, 0)); d = ImageDraw.Draw(im); d.rounded_rectangle([0, 0, w - 1, h - 1], 8, fill=tuple(bl["bg"]) + (255,))
        for i, l in enumerate(bl["lines"]): d.text((w / 2, int(sz * 0.15) + lh * i + lh // 2 + 2), l, font=f, fill=tuple(bl["fg"]), anchor="mm")
        layers.append(im)
    Wd = max(l.size[0] for l in layers); Hd = sum(l.size[1] for l in layers) + gap * (len(layers) - 1)
    out = Image.new("RGBA", (Wd, Hd), (0, 0, 0, 0)); y = 0
    for l in layers: out.alpha_composite(l, ((Wd - l.size[0]) // 2, y)); y += l.size[1] + gap
    return shadow(out, 8, 6, 0.55)
def hl_card(text, size=52):
    f = font(ANTON, size)
    while size > 34 and f.getlength(text) + 96 > LAY.get("hl_w", 960): size -= 2; f = font(ANTON, size)
    lh = int(size * 1.2); wd = int(f.getlength(text)) + 96; hh = lh + 40
    card = Image.new("RGBA", (wd, hh), (0, 0, 0, 0)); d = ImageDraw.Draw(card)
    d.rounded_rectangle([0, 0, wd - 1, hh - 1], 16, fill=(7, 16, 46, 232), outline=(255, 255, 255, 38), width=2)
    d.rounded_rectangle([14, 16, 22, hh - 17], 4, fill=YEL + (255,))
    d.text((52 + (wd - 76) // 2, 20 + lh // 2 + 3), text, font=f, fill=WHITE, anchor="mm")
    return shadow(card, 10, 8, 0.5)
def pill():
    f1 = font(ANTON, 36); f2 = font(FB, 30); cta, hd = "SIGA E COMPARTILHE", "@alextailandia"
    w1 = int(f1.getlength(cta)) + 48; w2 = int(f2.getlength(hd)) + 44; h = 68
    b = Image.new("RGBA", (w1 + w2, h), (0, 0, 0, 0)); d = ImageDraw.Draw(b); d.rounded_rectangle([0, 0, w1 + w2 - 1, h - 1], 34, fill=NAVY + (255,), outline=(255, 255, 255, 60), width=2)
    d.rounded_rectangle([0, 0, w1 + 26, h - 1], 34, fill=YEL + (255,)); d.text((24, h // 2 + 2), cta, font=f1, fill=NAVY, anchor="lm"); d.text((w1 + 34, h // 2 + 1), hd, font=f2, fill=WHITE, anchor="lm")
    return shadow(b, 6, 4, 0.5)
def cap_light(chunk, t):
    toks = [w.strip(".,?!").lower() for _, _, w in chunk]; sz = 56; f = font(FL, sz)
    while sz > 40 and sum(f.getlength(x + " ") for x in toks) > 900: sz -= 2; f = font(FL, sz)
    tw = sum(f.getlength(x) for x in toks) + f.getlength(" ") * (len(toks) - 1); lay = Image.new("RGBA", (int(tw) + 120, int(sz * 1.7)), (0, 0, 0, 0)); x = 60
    for tk, (ts, te, w) in zip(toks, chunk):
        a = clamp((t - ts) / 0.16)
        if a > 0:
            tmp = Image.new("RGBA", lay.size, (0, 0, 0, 0)); d = ImageDraw.Draw(tmp); sh = tmp.copy(); sd = ImageDraw.Draw(sh)
            sd.text((x, 34), tk, font=f, fill=(0, 0, 0, 235)); sh = sh.filter(ImageFilter.GaussianBlur(6)); d.text((x, 30), tk, font=f, fill=WHITE + (255,)); sh.alpha_composite(tmp)
            if a < 1: sh = sh.filter(ImageFilter.GaussianBlur(5 * (1 - a))); sh.putalpha(sh.getchannel("A").point(lambda v: int(v * a)))
            lay.alpha_composite(sh)
        x += f.getlength(tk + " ")
    return lay
def cinema(im):
    im = ImageEnhance.Contrast(im).enhance(1.06)
    a = np.asarray(im).astype(np.float32) / 255.0
    lum = (a * np.array([0.299, 0.587, 0.114], np.float32)).sum(2, keepdims=True)
    a = lum + (a - lum) * 0.86; a = np.clip(0.5 + (a - 0.5) * 1.14, 0, 1); a = a * 0.96 + 0.02
    sh = np.clip(1 - lum * 1.6, 0, 1)[..., 0]; hi = np.clip(lum * 1.4 - 0.4, 0, 1)[..., 0]
    a[..., 0] += -0.012 * sh + 0.030 * hi; a[..., 1] += 0.006 * sh + 0.010 * hi; a[..., 2] += 0.030 * sh - 0.020 * hi
    yy, xx = np.mgrid[0:H, 0:W]
    v = 1 - 0.34 * (((xx - W / 2) / (W / 2)) ** 2 * 0.9 + ((yy - H * 0.46) / (H * 0.62)) ** 2); a *= np.clip(v, 0.55, 1)[..., None]
    g = np.linspace(0, 1, H)[:, None, None]; a *= 1 - 0.45 * np.clip((g - 0.55) / 0.45, 0, 1)
    a += np.random.default_rng(int(a[::97, ::97].sum() * 1000) % 99999).normal(0, 0.010, a.shape).astype(np.float32)
    return Image.fromarray((np.clip(a, 0, 1) * 255).astype(np.uint8))
def endcard():
    if LAND:
        o = Image.new("RGBA", (W, H), (0, 0, 0, 255)); lg = Image.open(A + "logo_crop.png").convert("RGBA"); lg = lg.resize((640, int(lg.size[1] * 640 / lg.size[0])), Image.LANCZOS); o.alpha_composite(lg, ((W - 640) // 2, 250))
        o = o.convert("RGB"); d = ImageDraw.Draw(o); f1 = font(FB, 62); f2 = font(FB, 46)
        a, b = "Siga ", "@alextailandia"; tot = d.textlength(a, font=f1) + d.textlength(b, font=f1); x = W / 2 - tot / 2
        d.text((x, 560), a, font=f1, fill=WHITE); d.text((x + d.textlength(a, font=f1), 560), b, font=f1, fill=YEL)
        d.text((W / 2, 700), "CONTE COMIGO E EU CONTO COM VOCÊ", font=f2, fill=WHITE, anchor="mm")
        return o
    return endcard_v()
def endcard_v():
    o = Image.new("RGBA", (W, H), (0, 0, 0, 255)); lg = Image.open(A + "logo_crop.png").convert("RGBA"); lg = lg.resize((700, int(lg.size[1] * 700 / lg.size[0])), Image.LANCZOS); o.alpha_composite(lg, ((W - 700) // 2, 760))
    o = o.convert("RGB"); d = ImageDraw.Draw(o); f1 = font(FB, 62); f2 = font(FB, 46)
    a, b = "Siga ", "@alextailandia"; tot = d.textlength(a, font=f1) + d.textlength(b, font=f1); x = W / 2 - tot / 2
    d.text((x, 1340), a, font=f1, fill=WHITE); d.text((x + d.textlength(a, font=f1), 1340), b, font=f1, fill=YEL)
    d.text((W / 2, 1460), "CONTE COMIGO E", font=f2, fill=WHITE, anchor="mm"); d.text((W / 2, 1522), "EU CONTO COM VOCÊ", font=f2, fill=WHITE, anchor="mm")
    return o
CFG = json.load(open(sys.argv[1])); SPLIT = CFG.get("split"); LAND = CFG.get("landscape", False); LAY = CFG.get("lay", {})
if LAND: W, H = 1920, 1080
SP = CFG.get("speed", 1.2); BORDER = tuple(CFG["border"])
YC, YH, YT, YP = CFG.get("ypos", [1090, 1170, 1520, 1748])
ws = [w for w in json.load(open(CFG["words"])) if CFG["t0"] <= w[0] and w[1] <= CFG["t1"]]
for a_, b_ in CFG.get("drop", []): ws = [w for w in ws if not (a_ <= w[0] < b_)]
for w in ws:
    for o_, n_ in CFG.get("fix", {}).items():
        if w[2].strip() == o_: w[2] = (" " + n_) if n_ else ""
segs = []
for s, e, w in ws:
    a, b = s - 0.08, e + 0.20
    if segs and a - segs[-1][1] < 0.18: segs[-1][1] = max(segs[-1][1], b)
    else: segs.append([a, b])
for sg in segs: sg[1] = sg[0] + max(1, round((sg[1] - sg[0]) * FPS)) / FPS
starts = []; p = 0
for a, b in segs: starts.append(p); p += b - a
TALK = p / SP
def to_out(t):
    for (a, b), st in zip(segs, starts):
        if a <= t <= b + 1e-6: return (st + t - a) / SP
caps = []; cur = []; pe = None
for s, e, w in ws:
    if not w.strip(): continue
    os_, oe = to_out(s), to_out(e)
    if cur and (len(cur) >= 3 or os_ - pe > 0.5 or cur[-1][2].endswith((".", "?", "!")) or (cur[-1][2].endswith(",") and len(cur) >= 2)): caps.append(cur); cur = []
    cur.append((os_, oe, w)); pe = oe
if cur: caps.append(cur)
import re, unicodedata
def norm(s): return re.sub(r"[^a-z0-9]", "", unicodedata.normalize("NFD", s.lower()).encode("ascii", "ignore").decode())
nw = [norm(w[2]) for w in ws]; HLS = []
for ph, txt in CFG["hl"]:
    tk = [norm(x) for x in ph.split()]
    for i in range(len(nw) - len(tk) + 1):
        if nw[i:i + len(tk)] == tk: HLS.append([txt, to_out(ws[i][0]) - 0.05, to_out(ws[i + len(tk) - 1][1]) + 1.1]); break
    else: print("NÃO ACHEI", ph)
def to_out_near(t):
    best = None
    for (a, b), st in zip(segs, starts):
        if t < a: return st / SP
        if t <= b: return (st + t - a) / SP
    return TALK
if SPLIT:
    SPLIT["_keys"] = [[to_out_near(k[0]), k[1]] for k in SPLIT.get("keys", [])]
    SPLIT["_stamps"] = [[to_out_near(a), d, x] for a, d, x in SPLIT.get("stamps", [])]
HLS.sort(key=lambda h: h[1])
for i in range(len(HLS) - 1): HLS[i][2] = min(HLS[i][2], HLS[i + 1][1] - 0.05)
HLS = [h for h in HLS if h[2] - h[1] > 0.6]
_c = {}
def get(k, fn):
    if k not in _c: _c[k] = fn()
    return _c[k]
RED = (214, 30, 30)
def cam_at(t):
    ks = SPLIT["_keys"]
    if t <= ks[0][0]: return ks[0][1]
    for (ta, ca), (tb, cb) in zip(ks, ks[1:]):
        if t < tb:
            p = clamp((t - tb + 0.7) / 0.7); p = p * p * (3 - 2 * p)
            return [ca[i] + (cb[i] - ca[i]) * p for i in range(3)]
    return ks[-1][1]
def stamp(txt, sz=110):
    f = font(ANTON, sz)
    while f.getlength(txt) > 820: sz -= 4; f = font(ANTON, sz)
    w = int(f.getlength(txt)) + 80; h = int(sz * 1.35) + 30
    im = Image.new("RGBA", (w, h), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    d.rounded_rectangle([4, 4, w - 5, h - 5], 14, fill=(255, 255, 255, 235), outline=RED + (255,), width=9)
    d.text((w / 2, h / 2 + 2), txt, font=f, fill=RED, anchor="mm")
    return shadow(im.rotate(-6, expand=True, resample=Image.BICUBIC), 10, 8, 0.6)
def vframe_ring():
    PX, PY, PW, PH = SPLIT["box"]; r = 22; bw = 6
    im = Image.new("RGBA", (PW + 2 * bw, PH + 2 * bw), (12, 20, 48, 255)); d = ImageDraw.Draw(im)
    d.rounded_rectangle([0, 0, PW + 2 * bw - 1, PH + 2 * bw - 1], r + bw, fill=(255, 255, 255, 255))
    d.rounded_rectangle([bw, bw, PW + bw - 1, PH + bw - 1], r, fill=(0, 0, 0, 0))
    return im
def panel_video(base, raw_panel, t):
    PX, PY, PW, PH = SPLIT["box"]
    pv = ImageEnhance.Contrast(raw_panel).enhance(1.08); pv = ImageEnhance.Color(pv).enhance(0.92)
    base.paste(pv, (PX, PY)); R = get("ring", vframe_ring); base.alpha_composite(R, (PX - 6, PY - 6))
def panel(base, t):
    PX, PY, PW, PH = SPLIT["box"]
    img = get("img", lambda: Image.open(A + SPLIT["img"]).convert("RGB"))
    cx, cy, sc = cam_at(t); sc *= 1 + 0.012 * (t % 8)
    view = img.transform((PW, PH), Image.AFFINE, (1 / sc, 0, cx - PW / (2 * sc), 0, 1 / sc, cy - PH / (2 * sc)), resample=Image.BICUBIC, fillcolor=(12, 20, 48))
    view = ImageEnhance.Sharpness(view).enhance(1.5).convert("RGBA")
    m = Image.new("L", (PW, PH), 0); ImageDraw.Draw(m).rounded_rectangle([0, 0, PW - 1, PH - 1], 22, fill=255); view.putalpha(m)
    fr = Image.new("RGBA", (PW + 12, PH + 12), (0, 0, 0, 0)); ImageDraw.Draw(fr).rounded_rectangle([0, 0, PW + 11, PH + 11], 26, fill=(255, 255, 255, 255))
    fr.alpha_composite(view, (6, 6)); paste(base, shadow(fr, 12, 8, 0.6), PX - 36, PY - 30)
    for t0, du, txt in SPLIT["_stamps"]:
        p = (t - t0)
        if 0 <= p <= du:
            st = get(("s", txt), lambda: stamp(txt)); k = 1 + 0.9 * (1 - ease_out(clamp(p / 0.22))); a = clamp(p / 0.12) * (1 - clamp((p - du + 0.25) / 0.25))
            im = st.resize((int(st.size[0] * k), int(st.size[1] * k)), Image.LANCZOS)
            if a < 1: im.putalpha(im.getchannel("A").point(lambda v: int(v * a)))
            paste(base, im, PX + PW // 2 - im.size[0] // 2, PY + PH // 2 - im.size[1] // 2)
def frame(args):
    i, raw = args; t = i / FPS
    rawim = Image.frombytes("RGB", (W, H), raw)
    base = cinema(rawim).convert("RGBA")
    if SPLIT and SPLIT.get("broll"):
        PX, PY, PW, PH = SPLIT["box"]; panel_video(base, rawim.crop((PX, PY, PX + PW, PY + PH)), t)
        for t0, du, txt in SPLIT["_stamps"]:
            p = t - t0
            if 0 <= p <= du:
                st = get(("s", txt), lambda: stamp(txt)); k = 1 + 0.9 * (1 - ease_out(clamp(p / 0.22))); a = clamp(p / 0.12) * (1 - clamp((p - du + 0.25) / 0.25))
                im = st.resize((int(st.size[0] * k), int(st.size[1] * k)), Image.LANCZOS)
                if a < 1: im.putalpha(im.getchannel("A").point(lambda v: int(v * a)))
                paste(base, im, PX + PW // 2 - im.size[0] // 2, PY + PH // 2 - im.size[1] // 2)
    elif SPLIT: panel(base, t)
    base.alpha_composite(logo(), (-14, -12))
    for txt, t0, t1 in HLS:
        pin = ease_out(clamp((t - t0) / 0.28)); pout = clamp((t - t1) / 0.22)
        if pin <= 0 or pout >= 1: continue
        bx = get(("h", txt), lambda: hl_card(txt)); sc = (0.85 + 0.15 * ease_back(pin)) * (1 - 0.1 * pout); a = pin * (1 - pout)
        im = bx.resize((max(1, int(bx.size[0] * sc)), max(1, int(bx.size[1] * sc))), Image.LANCZOS)
        if a < 1: im.putalpha(im.getchannel("A").point(lambda v: int(v * a)))
        paste(base, im, LAY.get("hx", W // 2) - im.size[0] // 2, YH + int((1 - pin) * 24))
    T = get("t", lambda: title_capa(CFG["title"])); paste(base, T, LAY.get("tx", W // 2) - T.size[0] // 2, YT - T.size[1] // 2)
    P = get("p", pill); paste(base, P, (W - P.size[0]) // 2, YP)
    for ch in caps:
        if ch[0][0] - 0.02 <= t <= ch[-1][1] + 0.18:
            cp = cap_light(ch, t); paste(base, cp, (W - cp.size[0]) // 2, YC); break
    out = base.convert("RGB"); ImageDraw.Draw(out).rectangle([0, 0, W - 1, H - 1], outline=BORDER, width=8)
    return out.tobytes()
if __name__ == "__main__":
    print("fala %.1f s, caps %d, hls %d" % (TALK, len(caps), len(HLS)))
    if os.environ.get("DRY"): sys.exit()
    WD = A + CFG["name"] + "/"; os.makedirs(WD, exist_ok=True)
    SW, SH = [int(v) for v in subprocess.run(["ffprobe", "-v", "error", "-select_streams", "v", "-show_entries", "stream=width,height", "-of", "csv=p=0", A + CFG["src"]], capture_output=True, text=True).stdout.strip().split(",")[:2]]
    TOPH = SPLIT["top_h"] if SPLIT else 1920
    cw = int(SH * 1080 / TOPH) // 2 * 2; x0 = int(min(max(0, CFG["cx"] * SW - cw / 2), SW - cw))
    vf = ";".join("[0:v]trim=%.3f:%.3f,setpts=PTS-STARTPTS[v%d]" % (a, b, i) for i, (a, b) in enumerate(segs))
    vf += ";" + "".join("[v%d]" % i for i in range(len(segs))) + "concat=n=%d:v=1:a=0,setpts=PTS/%.2f,fps=30,crop=%d:1080:%d:0,scale=1080:1920:flags=lanczos[o]" % (len(segs), SP, cw, x0)
    AF = "highpass=f=80,afftdn=nf=-28,equalizer=f=3000:t=q:w=1.2:g=2.5,acompressor=threshold=-24dB:ratio=3:attack=8:release=120:makeup=4"
    af = ";".join("[0:a]atrim=%.3f:%.3f,asetpts=PTS-STARTPTS,afade=t=in:d=0.012,afade=t=out:st=%.3f:d=0.012[a%d]" % (a, b, b - a - 0.012, i) for i, (a, b) in enumerate(segs))
    af += ";" + "".join("[a%d]" % i for i in range(len(segs))) + "concat=n=%d:v=0:a=1,%s,loudnorm=I=-14:TP=-1.5:LRA=7,atempo=%.2f[o]" % (len(segs), AF, SP)
    END = 3.0; TOT = TALK + END
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-ss", str(max(0, CFG["t0"] - 5)), "-t", str(CFG["t1"] - CFG["t0"] + 10), "-i", A + CFG["src"], "-c", "copy", WD + "src.mp4"], check=True)
    off = max(0, CFG["t0"] - 5)
    vf = vf.replace("trim=", "trim=").replace("[0:v]trim=", "[0:v]trim=")
    vf2 = ";".join("[0:v]trim=%.3f:%.3f,setpts=PTS-STARTPTS[v%d]" % (a - off, b - off, i) for i, (a, b) in enumerate(segs)) + vf[vf.index(";[v0]"):] if len(segs) > 1 else None
    vf2 = ";".join("[0:v]trim=%.3f:%.3f,setpts=PTS-STARTPTS[v%d]" % (a - off, b - off, i) for i, (a, b) in enumerate(segs)) + ";" + "".join("[v%d]" % i for i in range(len(segs))) + "concat=n=%d:v=1:a=0,setpts=PTS/%.2f,fps=30,crop=%d:1080:%d:0,scale=1080:1920:flags=lanczos[o]" % (len(segs), SP, cw, x0)
    af2 = ";".join("[0:a]atrim=%.3f:%.3f,asetpts=PTS-STARTPTS,afade=t=in:d=0.012,afade=t=out:st=%.3f:d=0.012[a%d]" % (a - off, b - off, b - a - 0.012, i) for i, (a, b) in enumerate(segs)) + ";" + "".join("[a%d]" % i for i in range(len(segs))) + "concat=n=%d:v=0:a=1,%s,loudnorm=I=-14:TP=-1.5:LRA=7,atempo=%.2f,apad=whole_dur=%.2f[o]" % (len(segs), AF, SP, TOT)
    sel = "+".join("between(t,%.3f,%.3f)" % (a - off, b - off - 0.001) for a, b in segs)
    vf2 = "[0:v]fps=30,select='%s',setpts=N/30/TB,setpts=PTS/%.2f,fps=30,crop=%d:%d:%d:0,scale=1080:%d:flags=lanczos,pad=1080:1920:0:0:0x0C1430[o]" % (sel, SP, cw, SH, x0, TOPH)
    if LAND: vf2 = "[0:v]fps=30,select='%s',setpts=N/30/TB,setpts=PTS/%.2f,fps=30,scale=1920:1080:flags=lanczos[o]" % (sel, SP)
    ins = ["-i", WD + "src.mp4"]
    if SPLIT and SPLIT.get("broll"):
        PX, PY, PW, PH = SPLIT["box"]; sh = SPLIT["broll"]; parts = []
        for i, (ts, clip, cs) in enumerate(sh):
            o0 = to_out_near(ts); o1 = to_out_near(sh[i + 1][0]) if i + 1 < len(sh) else TALK; du = o1 - o0
            if du <= 0.05: continue
            pf = WD + "br%02d.mp4" % i; parts.append(pf)
            subprocess.run(["ffmpeg", "-v", "error", "-y", "-ss", str(cs), "-i", A + clip, "-t", "%.3f" % (du * SP + 0.5), "-an", "-vf", "setpts=PTS/%.2f,fps=30,scale=%d:%d:force_original_aspect_ratio=increase,crop=%d:%d,trim=duration=%.3f" % (SP, PW, PH, PW, PH, du), "-c:v", "libx264", "-crf", "16", "-preset", "fast", pf], check=True)
        open(WD + "br.txt", "w").write("".join("file '%s'\n" % p for p in parts))
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "concat", "-safe", "0", "-i", WD + "br.txt", "-c", "copy", WD + "broll.mp4"], check=True)
        ins += ["-i", WD + "broll.mp4"]; vf2 = vf2.replace("[o]", "[m]") + ";[1:v]setpts=PTS-STARTPTS[b];[m][b]overlay=%d:%d:eof_action=repeat[o]" % (PX, PY)
    subprocess.run(["ffmpeg", "-v", "error", "-y"] + ins + ["-filter_complex", vf2, "-map", "[o]", "-c:v", "libx264", "-crf", "16", WD + "v.mp4"], check=True)
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", WD + "src.mp4", "-filter_complex", af2, "-map", "[o]", "-ar", "48000", "-ac", "2", WD + "voice.wav"], check=True)
    aud = WD + "voice.wav"
    if os.path.exists(A + "music.mp3"):
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-stream_loop", "-1", "-i", A + "music.mp3", "-af", "aresample=48000,aformat=channel_layouts=stereo,atrim=0:%.2f,asetpts=PTS-STARTPTS,loudnorm=I=-24:TP=-3:LRA=7,afade=t=in:d=1.5,afade=t=out:st=%.2f:d=2.5" % (TOT, TOT - 2.5), "-ar", "48000", WD + "mu.wav"], check=True)
        mix = "[0:a]asplit=2[vm][vs];[1:a][vs]sidechaincompress=threshold=0.02:ratio=3:attack=15:release=500[du];[vm][du]amix=inputs=2:normalize=0:duration=first,alimiter=limit=0.95[a]"
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", WD + "voice.wav", "-i", WD + "mu.wav", "-filter_complex", mix, "-map", "[a]", "-ar", "48000", WD + "final.wav"], check=True); aud = WD + "final.wav"
    N = int(TALK * FPS)
    def jobs():
        p = subprocess.Popen(["ffmpeg", "-v", "error", "-i", WD + "v.mp4", "-frames:v", str(N), "-f", "rawvideo", "-pix_fmt", "rgb24", "-"], stdout=subprocess.PIPE); i = 0; n = W * H * 3
        while True:
            b = p.stdout.read(n)
            if len(b) < n: break
            yield (i, b); i += 1
    OUT = CFG["out"]
    pr = subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", "%dx%d" % (W, H), "-r", "30", "-i", "-", "-i", aud, "-vf", "scale=1280:720" if LAND else "scale=720:1280", "-c:v", "libx264", "-preset", "medium", "-crf", "23", "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "160k", "-shortest", "-movflags", "+faststart", OUT], stdin=subprocess.PIPE)
    with Pool(4) as pool:
        for b in pool.imap(frame, jobs(), chunksize=4): pr.stdin.write(b)
    e = endcard(); eb = e.tobytes()
    for _ in range(int(END * FPS)): pr.stdin.write(eb)
    pr.stdin.close(); pr.wait(); print("pronto", OUT)
