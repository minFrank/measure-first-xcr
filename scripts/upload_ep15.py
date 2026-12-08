#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""upload_ep15.py — ep15 图上传微信 CDN（照 ep14 upload_ep14_fig.py）
cover + method + sample_collage → CDN URL → cdn_urls.json"""
import json, re, urllib.request, uuid, os

TOOLS = r"C:/Users/Frank/.hermes/workspace/TOOLS.md"
ASSETS = r"D:/work/ocr-realtest/ocr-bench/ep15"
IMAGES = [
    ("cover.png", "cover"),
    ("method.png", "method"),
    ("sample_collage.png", "samples"),
]

t = open(TOOLS, encoding="utf-8", errors="replace").read()
app_id = re.search(r"WECHAT_APP_ID\s*=\s*['\"]?([\w-]+)", t).group(1)
secret = re.search(r"WECHAT_APP_SECRET\s*=\s*['\"]?([\w-]+)", t).group(1)

tok_url = f"https://api.weixin.qq.com/cgi-bin/token?grant_type=client_credential&appid={app_id}&secret={secret}"
tok = json.loads(urllib.request.urlopen(tok_url, timeout=30).read())["access_token"]

cdn = {}
for fname, key in IMAGES:
    img = os.path.join(ASSETS, fname)
    if not os.path.exists(img):
        print(f"跳过（缺）: {fname}")
        continue
    url = f"https://api.weixin.qq.com/cgi-bin/media/uploadimg?access_token={tok}"
    data = open(img, "rb").read()
    boundary = uuid.uuid4().hex
    body = (
        f"--{boundary}\r\n"
        f'Content-Disposition: form-data; name="media"; filename="{fname}"\r\n'
        f"Content-Type: image/png\r\n\r\n"
    ).encode() + data + f"\r\n--{boundary}--\r\n".encode()
    req = urllib.request.Request(url, data=body,
                                 headers={"Content-Type": f"multipart/form-data; boundary={boundary}"})
    resp = json.loads(urllib.request.urlopen(req, timeout=60).read())
    if "url" in resp:
        cdn[key] = resp["url"]
        print(f"✓ {fname} → CDN")
    else:
        print(f"✗ {fname}: {resp}")

with open(os.path.join(ASSETS, "cdn_urls.json"), "w", encoding="utf-8") as f:
    json.dump(cdn, f, ensure_ascii=False, indent=2)
print(f"CDN URLs → {ASSETS}/cdn_urls.json")
