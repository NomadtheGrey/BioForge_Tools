#!/usr/bin/env python3
# contact_sheet.py — pictures-first review stage for the asset pipe.
#
# One sheet Adam can eyeball before anything else: bench day + torch
# pictures big at the top, then the Blender recipe receipt underneath
# (sliders poked, part feels/recipes, size, notes) and a verdict line.
# Only keepers stay in assets/ and ride GitHub WIP -> main; rejected
# pokes live and die locally. Merge is Adam's explicit word, always.
#
# Usage:
#   python3 pipe/contact_sheet.py assets/weird-forge
#   python3 pipe/contact_sheet.py assets/*            # batch grid
#   python3 pipe/contact_sheet.py --keepers-only assets/*
#   python3 pipe/contact_sheet.py --out sheet.png assets/weird-forge
#
# Pictures may be real PNGs or the .png.b64 text form that rides GitHub;
# either is read. Output PNG plus a .b64 twin for the same pipeline.
import argparse, base64, hashlib, io, json, pathlib, sys
from collections import Counter
from PIL import Image, ImageDraw, ImageFont

BG, INK, MUTED, LINE = (24, 26, 24), (238, 240, 232), (170, 176, 164), (70, 76, 68)
KEEPER, REJECTED, UNREVIEWED = (120, 220, 140), (235, 120, 110), (240, 200, 110)
VERDICT_COLORS = {"keeper": KEEPER, "rejected": REJECTED}
FONT_DIRS = ["/usr/share/fonts/truetype/dejavu", "/usr/share/fonts"]


def font(size, bold=False):
    name = "DejaVuSans-Bold.ttf" if bold else "DejaVuSans.ttf"
    for d in FONT_DIRS:
        p = pathlib.Path(d) / name
        if p.exists():
            return ImageFont.truetype(str(p), size)
    return ImageFont.load_default()


def load_json(path):
    return json.loads(path.read_text()) if path.exists() else {}


def load_picture(folder, piece, kind):
    """Bench picture as PNG bytes, from the real file or its .b64 twin."""
    for cand in (folder / f"{piece}-bench-{kind}.png",
                 folder / f"{piece}-bench-{kind}.png.b64"):
        if cand.exists():
            data = cand.read_bytes()
            return base64.b64decode(data) if cand.suffix == ".b64" else data
    return None


def piece_row(folder):
    man = load_json(folder / "manifest.json")
    piece = man.get("piece", folder.name)
    side = load_json(folder / f"{piece}.sidecar.json")
    pics = {}
    for kind in ("day", "torch"):
        raw = load_picture(folder, piece, kind)
        img = Image.open(io.BytesIO(raw)).convert("RGB") if raw else None
        if img:  # crop bench chrome off the top; the piece is the subject
            img = img.crop((0, round(img.height * 0.20), img.width, img.height))
        pics[kind] = img
    return {"folder": folder, "piece": piece, "manifest": man,
            "sidecar": side, "pics": pics,
            "verdict": str(man.get("verdict", "unreviewed")).lower()}


def wrap(draw, text, fnt, width):
    lines, cur = [], ""
    for word in str(text).split():
        trial = f"{cur} {word}".strip()
        if draw.textlength(trial, font=fnt) <= width or not cur:
            cur = trial
        else:
            lines.append(cur); cur = word
    if cur:
        lines.append(cur)
    return lines


def receipt_lines(row):
    """Plain-word recipe receipt: sliders, feels/recipes, size, notes."""
    man, side = row["manifest"], row["sidecar"]
    lines = []
    sliders = side.get("sliders_applied") or {}
    if sliders:
        bits = []
        for key in sorted(sliders):
            s = sliders[key]
            val = s.get("value")
            val = round(val, 3) if isinstance(val, float) else val
            bits.append(f"{s.get('plain_word', key)} {val}")
        lines.append("Sliders: " + " · ".join(bits))
    elif man.get("sliders"):
        lines.append("Sliders: " + " · ".join(
            f"{k} {v}" for k, v in sorted(man["sliders"].items())))
    parts = side.get("parts") or []
    if parts:
        feels = Counter(p.get("bf_feel") for p in parts if p.get("bf_feel"))
        recipes = Counter(p.get("bf_recipe") for p in parts if p.get("bf_recipe"))
        lines.append(f"{len(parts)} parts · feels: " +
                     ", ".join(f"{k}×{v}" for k, v in sorted(feels.items())))
        lines.append("Blender recipes: " +
                     ", ".join(f"{k}×{v}" for k, v in sorted(recipes.items())))
    size = (side.get("overall_bbox_blender_zup_m") or {}).get("size_m")
    if size:
        lines.append("Size: " + " × ".join(f"{s:.2f}" for s in size) + " m")
    if side.get("build_stats"):
        lines.append(str(side["build_stats"]))
    if man.get("notes"):
        lines.append(str(man["notes"]))
    return lines


def render(rows):
    thumb_w, pad, label_h = 560, 24, 30
    width = pad * 3 + thumb_w * 2
    title_f, head_f, body_f, small_f = font(34, True), font(26, True), font(21), font(19)
    # Measure first so the sheet is exactly as tall as its content.
    probe = ImageDraw.Draw(Image.new("RGB", (width, 10)))
    blocks = []
    for row in rows:
        thumbs = {}
        for kind, img in row["pics"].items():
            if img:
                h = round(img.height * thumb_w / img.width)
                thumbs[kind] = img.resize((thumb_w, h), Image.LANCZOS)
        pic_h = max((t.height for t in thumbs.values()), default=120)
        text = []
        for line in receipt_lines(row):
            text += wrap(probe, line, body_f, width - pad * 2)
        blocks.append((row, thumbs, pic_h, text))
    height = pad + 52
    for _, _, pic_h, text in blocks:
        height += 44 + label_h + pic_h + 12 + len(text) * 28 + 40 + pad
    sheet = Image.new("RGB", (width, height), BG)
    d = ImageDraw.Draw(sheet)
    d.text((pad, pad), "BioForge asset pipe — contact sheet", font=title_f, fill=INK)
    d.text((pad, pad + 44), "Pictures first. Keepers stay in assets/ and ride "
           "WIP; rejected pokes die locally. Merge on Adam's word.",
           font=small_f, fill=MUTED)
    y = pad + 52 + 30
    for row, thumbs, pic_h, text in blocks:
        verdict = row["verdict"]
        d.text((pad, y), row["piece"], font=head_f, fill=INK)
        tag = verdict.upper()
        tw = d.textlength(tag, font=head_f)
        d.text((width - pad - tw, y), tag, font=head_f,
               fill=VERDICT_COLORS.get(verdict, UNREVIEWED))
        y += 44
        for i, kind in enumerate(("day", "torch")):
            x = pad + i * (thumb_w + pad)
            d.text((x, y), kind, font=small_f, fill=MUTED)
            img = thumbs.get(kind)
            if img:
                sheet.paste(img, (x, y + label_h))
            else:
                d.rectangle([x, y + label_h, x + thumb_w, y + label_h + pic_h],
                            outline=LINE)
                d.text((x + 16, y + label_h + 16), f"no {kind} picture yet",
                       font=body_f, fill=MUTED)
        y += label_h + pic_h + 12
        for line in text:
            d.text((pad, y), line, font=body_f, fill=INK)
            y += 28
        y += 8
        d.line([pad, y, width - pad, y], fill=LINE)
        y += pad + 32
    return sheet.crop((0, 0, width, y - pad))


def main(argv=None):
    ap = argparse.ArgumentParser(
        description="Pictures-first contact sheet for asset pipe pieces.")
    ap.add_argument("folders", nargs="+", help="assets/<piece> folders")
    ap.add_argument("--out", help="output PNG (default: in the piece folder, "
                                  "or ./contact-sheet.png for a batch)")
    ap.add_argument("--keepers-only", action="store_true",
                    help="only pieces whose manifest verdict is keeper")
    args = ap.parse_args(argv)
    rows = [piece_row(pathlib.Path(f)) for f in args.folders]
    if args.keepers_only:
        rows = [r for r in rows if r["verdict"] == "keeper"]
    if not rows:
        print("NO PIECES (keepers-only filter left nothing)", file=sys.stderr)
        return 1
    sheet = render(rows)
    if args.out:
        out = pathlib.Path(args.out)
    elif len(rows) == 1:
        out = rows[0]["folder"] / f"{rows[0]['piece']}-contact-sheet.png"
    else:
        out = pathlib.Path("contact-sheet.png")
    out.parent.mkdir(parents=True, exist_ok=True)
    sheet.save(out, optimize=True)
    data = out.read_bytes()
    # .b64 twin rides the same UTF-8 GitHub pipeline as GLB/PNG.
    pathlib.Path(str(out) + ".b64").write_text(base64.b64encode(data).decode())
    print("CONTACT_SHEET", out, sheet.width, "x", sheet.height,
          len(data), "bytes sha256", hashlib.sha256(data).hexdigest())
    print("PIECES", ", ".join(f"{r['piece']}={r['verdict']}" for r in rows))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
