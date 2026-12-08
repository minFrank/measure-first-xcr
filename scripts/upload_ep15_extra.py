#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""upload_ep15_extra.py — 官网截图上传 CDN"""
import json, re, urllib.request, uuid, os

TOOLS = r"C:/Users/Frank/.hermes/workspace/TOOLS.md"
A = r"D:/work/ocr-realtest/ocr-bench/ep15/assets"
CDN_F = r"D:/work/ocr-realtest/ocr-bench/ep15/cdn_urls.json"

t = open(TOOLS, encoding="utf-8", errors="replace").read()
app_id = re.search(r"WECHAT_APP_ID\s*=\s*['\"]?([\w-]+)", t).group(1)
secret = re.search(r"WECHAT_APP_SECRET\s*=\s*['\"]?([\w-]+)", t).group(1)
tok = json.loads(urllib.request.urlopen(
    f"https://api.weixin.qq.com/cgi-bin/token?grant_type=client_credential&appid={app_id}&secret={secret}",
    timeout=30).read())["access_token"]

cdn = json.loads(open(CDN_F, encoding="utf-8").read())
for fname, key in [("deepseek-official.png", "deepseek"), ("hunyuan-official.png", "hunyuan")]:
    img = os.path.join(A, fname)
    if not os.path.exists(img):
        print("缺", fname); continue
    data = open(img, "rb").read()
    b = uuid.uuid4().hex
    body = (f'--{b}\r\nContent-Disposition: form-data; name="media"; filename="{fname}"\r\nContent-Type: image/png\r\n\r\n').encode() + data + f'\r\n--{b}--\r\n'.encode()
    req = urllib.request.Request(
        f"https://api.weixin.qq.com/cgi-bin/media/uploadimg?access_token={tok}",
        data=body, headers={"Content-Type": f"multipart/form-data; boundary={b}"})
    r = json.loads(urllib.request.urlopen(req, timeout=60).read())
    if "url" in r:
        cdn[key] = r["url"]
        print("✓", fname)

json.dump(cdn, open(CDN_F, "w", encoding="utf-8"), ensure_ascii=False, indent=2)
print("cdn updated")
