#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""make_collage.py — ep15 样本拼图（典型样本 grid）"""
from PIL import Image, ImageDraw, ImageFont
from pathlib import Path

SAMPLES = Path(r"D:/work/ocr-realtest/ocr-bench/samples")
OUT = Path(r"D:/work/ocr-realtest/ocr-bench/ep15")
# 典型样本（每个场景挑一张）
picks = [
    ("invoice_01", "发票"),
    ("resume_01", "简历"),
    ("menu_01", "菜单"),
    ("iam_test_100_115", "手写"),
    ("shot_03", "截图"),
    ("mixed_01", "混合"),
]
imgs = []
for sid, label in picks:
    d = SAMPLES / sid
    img_file = None
    for f in (d / "images").glob("*") if (d / "images").exists() else d.glob("*"):
        if f.suffix.lower() in (".png", ".jpg", ".jpeg"):
            img_file = f
            break
    if img_file and img_file.exists():
        im = Image.open(img_file).convert("RGB")
        im.thumbnail((360, 280))
        imgs.append((im, label))

if not imgs:
    print("没找到样本图")
else:
    cols, rows = 2, (len(imgs) + 1) // 2
    cw, ch, pad, label_h = 370, 290, 16, 32
    W = cols * cw + (cols + 1) * pad
    H = rows * (ch + label_h) + (rows + 1) * pad
    canvas = Image.new("RGB", (W, H), (250, 250, 251))
    draw = ImageDraw.Draw(canvas)
    try:
        font = ImageFont.truetype("C:/Windows/Fonts/msyh.ttc", 20)
    except Exception:
        font = ImageFont.load_default()
    for i, (im, label) in enumerate(imgs):
        r, c = divmod(i, cols)
        x = pad + c * (cw + pad)
        y = pad + r * (ch + label_h + pad)
        # 图居中
        ox = x + (cw - im.width) // 2
        oy = y + (ch - im.height) // 2
        canvas.paste(im, (ox, oy))
        draw.text((x + cw // 2, y + ch + 6), label, fill=(60, 60, 66), font=font, anchor="ma")
    out = OUT / "sample_collage.png"
    canvas.save(out)
    print(f"拼图 → {out}  ({W}x{H}, {len(imgs)} 样本)")
