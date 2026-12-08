"""生成 12 个新控制组表格（补真实难点）。

题型：多级表头 / 行列同跨 / 倾斜拍照 / 手写体 / 跨页续表 / 空表头 /
      超宽 8 列 / 左上角合并 / 无边框密集 / 三层嵌套 / 数字格式 / 中英混排
"""
import subprocess
from pathlib import Path

SAMPLES = Path(r"D:/work/ocr-realtest/ocr-bench/samples")
WORK = Path(r"D:/work/ocr-realtest/ocr-bench/mf-ep16/assets/ctrl2")
WORK.mkdir(parents=True, exist_ok=True)
CHROME = r"C:/Users/Frank/AppData/Local/ms-playwright/chromium-1243/chrome-win64/chrome.exe"

BASE_CSS = """
* { margin:0; padding:0; box-sizing:border-box; }
body { background:#fff; padding:24px; display:flex; justify-content:center; }
table { border-collapse:collapse; font-family:%(font)s; font-size:%(fs)s; color:#111; }
td, th { border:1px solid #333; padding:%(pad)s; text-align:center; vertical-align:middle; }
th { background:#f0f2f5; font-weight:600; }
%(extra)s
"""

SHEETS = {
    "ctrl_multi_level_header": dict(
        font='"Microsoft YaHei"', fs="15px", pad="8px 12px", extra="",
        html="""<table>
<tr><th rowspan="3">部门</th><th colspan="4">2026 年上半年营收（万元）</th><th rowspan="3">同比</th></tr>
<tr><th colspan="2">一季度</th><th colspan="2">二季度</th></tr>
<tr><th>线上</th><th>线下</th><th>线上</th><th>线下</th></tr>
<tr><td>华东</td><td>128.4</td><td>96.2</td><td>141.7</td><td>88.5</td><td>+12.3%</td></tr>
<tr><td>华南</td><td>98.1</td><td>74.6</td><td>105.3</td><td>70.2</td><td>+8.7%</td></tr>
<tr><td>华北</td><td>76.5</td><td>63.8</td><td>81.2</td><td>59.4</td><td>+5.1%</td></tr>
</table>"""),
    "ctrl_span_both": dict(
        font='"Microsoft YaHei"', fs="15px", pad="8px 14px", extra="",
        html="""<table>
<tr><th rowspan="2" colspan="2">项目</th><th colspan="2">计划</th><th colspan="2">实际</th></tr>
<tr><th>数量</th><th>金额</th><th>数量</th><th>金额</th></tr>
<tr><td rowspan="2">A 类</td><td>Q1</td><td>120</td><td>36.0</td><td>118</td><td>35.4</td></tr>
<tr><td>Q2</td><td>135</td><td>40.5</td><td>140</td><td>42.0</td></tr>
<tr><td rowspan="2">B 类</td><td>Q1</td><td>80</td><td>24.0</td><td>76</td><td>22.8</td></tr>
<tr><td>Q2</td><td>90</td><td>27.0</td><td>93</td><td>27.9</td></tr>
</table>"""),
    "ctrl_skewed_photo": dict(
        font='"SimSun"', fs="14px", pad="7px 10px",
        extra="body { background:#e8e6e1; } table { transform:rotate(-3.5deg) skewY(2deg); box-shadow:0 6px 18px rgba(0,0,0,.25); } td,th { border-color:#555; }",
        html="""<table>
<tr><th>日期</th><th>客户</th><th>金额</th><th>状态</th></tr>
<tr><td>2026-03-02</td><td>恒达建材</td><td>8,650.00</td><td>已结算</td></tr>
<tr><td>2026-03-05</td><td>明远物流</td><td>12,300.00</td><td>待结算</td></tr>
<tr><td>2026-03-09</td><td>华信电子</td><td>5,880.50</td><td>已结算</td></tr>
<tr><td>2026-03-14</td><td>中泰机械</td><td>9,420.00</td><td>已结算</td></tr>
</table>"""),
    "ctrl_handwriting": dict(
        font='"KaiTi", "STKaiti"', fs="19px", pad="10px 14px",
        extra="td,th { border:1.5px solid #4a4a4a; font-style:italic; } th { background:#faf7ef; }",
        html="""<table>
<tr><th>姓名</th><th>单位</th><th>电话</th><th>备注</th></tr>
<tr><td>李建军</td><td>三车间</td><td>13805623177</td><td>夜班</td></tr>
<tr><td>王秀兰</td><td>质检部</td><td>13907218843</td><td></td></tr>
<tr><td>张海涛</td><td>二车间</td><td>15802336610</td><td>调岗</td></tr>
</table>"""),
    "ctrl_cross_page": dict(
        font='"Microsoft YaHei"', fs="14px", pad="7px 11px",
        extra="table { border-top:3px double #333; }",
        html="""<table>
<tr><th colspan="5">附件 2：设备清单（续）</th></tr>
<tr><th>序号</th><th>设备名称</th><th>型号</th><th>数量</th><th>单价（元）</th></tr>
<tr><td>11</td><td>空压机</td><td>GA-37</td><td>2</td><td>86,500</td></tr>
<tr><td>12</td><td>冷却塔</td><td>CT-200</td><td>1</td><td>42,800</td></tr>
<tr><td>13</td><td>配电柜</td><td>GGD-2</td><td>4</td><td>15,600</td></tr>
<tr><td>合计</td><td colspan="3">—</td><td>325,400</td></tr>
</table>"""),
    "ctrl_empty_header": dict(
        font='"Microsoft YaHei"', fs="15px", pad="8px 12px", extra="",
        html="""<table>
<tr><td></td><td></td><th>产量</th><th>合格率</th></tr>
<tr><th>一号线</th><td>白班</td><td>1,240</td><td>98.6%</td></tr>
<tr><th></th><td>夜班</td><td>1,105</td><td>97.2%</td></tr>
<tr><th>二号线</th><td>白班</td><td>980</td><td>99.1%</td></tr>
<tr><th></th><td>夜班</td><td>912</td><td>98.4%</td></tr>
</table>"""),
    "ctrl_ultra_wide": dict(
        font='"Microsoft YaHei"', fs="12px", pad="5px 7px", extra="",
        html="""<table>
<tr><th>编号</th><th>名称</th><th>规格</th><th>材质</th><th>单重(g)</th><th>库存</th><th>单价(元)</th><th>供应商</th></tr>
<tr><td>W-0012</td><td>轴承座</td><td>φ45×120</td><td>铸铁 HT250</td><td>860</td><td>1,280</td><td>45.60</td><td>恒力精工</td></tr>
<tr><td>W-0013</td><td>连接轴</td><td>φ32×305</td><td>45# 钢</td><td>1,420</td><td>640</td><td>88.20</td><td>中信机械</td></tr>
<tr><td>W-0014</td><td>密封圈</td><td>φ58×3.5</td><td>氟橡胶</td><td>18</td><td>12,500</td><td>2.35</td><td>华密橡塑</td></tr>
<tr><td>W-0015</td><td>齿轮</td><td>m2 z28</td><td>20CrMnTi</td><td>2,150</td><td>320</td><td>156.00</td><td>恒力精工</td></tr>
</table>"""),
    "ctrl_merged_corner": dict(
        font='"Microsoft YaHei"', fs="15px", pad="8px 12px", extra="",
        html="""<table>
<tr><th rowspan="2" colspan="2">区域</th><th colspan="3">季度达成率</th></tr>
<tr><th>Q1</th><th>Q2</th><th>Q3</th></tr>
<tr><td rowspan="2">北方</td><td>北京</td><td>102%</td><td>98%</td><td>105%</td></tr>
<tr><td>天津</td><td>96%</td><td>101%</td><td>99%</td></tr>
<tr><td rowspan="2">南方</td><td>上海</td><td>110%</td><td>108%</td><td>112%</td></tr>
<tr><td>广州</td><td>99%</td><td>97%</td><td>103%</td></tr>
</table>"""),
    "ctrl_borderless_dense": dict(
        font='"Microsoft YaHei"', fs="13px", pad="5px 9px",
        extra="td,th { border:none; } tr:nth-child(odd) { background:#f7f8fa; } th { background:#e3e7ee; }",
        html="""<table>
<tr><th>时间</th><th>站点</th><th>PM2.5</th><th>PM10</th><th>SO₂</th><th>NO₂</th><th>O₃</th><th>AQI</th><th>等级</th></tr>
<tr><td>08:00</td><td>市中心</td><td>48</td><td>72</td><td>9</td><td>31</td><td>88</td><td>67</td><td>良</td></tr>
<tr><td>08:00</td><td>工业区</td><td>86</td><td>124</td><td>22</td><td>48</td><td>71</td><td>112</td><td>轻度污染</td></tr>
<tr><td>08:00</td><td>风景区</td><td>26</td><td>41</td><td>5</td><td>18</td><td>95</td><td>38</td><td>优</td></tr>
<tr><td>09:00</td><td>市中心</td><td>51</td><td>76</td><td>10</td><td>33</td><td>92</td><td>71</td><td>良</td></tr>
<tr><td>09:00</td><td>工业区</td><td>91</td><td>131</td><td>24</td><td>51</td><td>74</td><td>118</td><td>轻度污染</td></tr>
</table>"""),
    "ctrl_nested_3level": dict(
        font='"Microsoft YaHei"', fs="13px", pad="6px 10px", extra="",
        html="""<table>
<tr><th rowspan="3">产品线</th><th colspan="6">年度销量（台）</th><th rowspan="3">目标完成率</th></tr>
<tr><th colspan="2">上半年</th><th colspan="2">下半年</th><th colspan="2">全年</th></tr>
<tr><th>国内</th><th>海外</th><th>国内</th><th>海外</th><th>国内</th><th>海外</th></tr>
<tr><td>A 系列</td><td>4,820</td><td>1,960</td><td>5,340</td><td>2,180</td><td>10,160</td><td>4,140</td><td>104.4%</td></tr>
<tr><td>B 系列</td><td>2,340</td><td>880</td><td>2,610</td><td>1,120</td><td>4,950</td><td>2,000</td><td>96.3%</td></tr>
</table>"""),
    "ctrl_numbers_mixed": dict(
        font='"Microsoft YaHei"', fs="15px", pad="8px 12px", extra="",
        html="""<table>
<tr><th>指标</th><th>本期</th><th>上期</th><th>变化</th></tr>
<tr><td>营业收入（元）</td><td>1,286,450.00</td><td>1,104,320.00</td><td>+16.5%</td></tr>
<tr><td>毛利率</td><td>38.72%</td><td>41.05%</td><td>-2.33pp</td></tr>
<tr><td>净利率</td><td>12.48%</td><td>10.91%</td><td>+1.57pp</td></tr>
<tr><td>资产负债率</td><td>56.3%</td><td>61.8%</td><td>-5.5pp</td></tr>
<tr><td>每股收益</td><td>0.847</td><td>0.692</td><td>+22.4%</td></tr>
</table>"""),
    "ctrl_multi_lang": dict(
        font='"Microsoft YaHei"', fs="14px", pad="7px 11px", extra="",
        html="""<table>
<tr><th>Model / 模型</th><th>Params / 参数量</th><th>WER / 词错率</th><th>Status / 状态</th></tr>
<tr><td>Whisper-large-v3</td><td>1550M</td><td>9.8%</td><td>Released / 已发布</td></tr>
<tr><td>FunASR-Paraformer</td><td>220M</td><td>11.2%</td><td>Released / 已发布</td></tr>
<tr><td>SenseVoice-Small</td><td>234M</td><td>10.5%</td><td>Released / 已发布</td></tr>
</table>"""),
}


def main():
    for name, cfg in SHEETS.items():
        d = SAMPLES / name
        d.mkdir(parents=True, exist_ok=True)
        css = BASE_CSS % cfg
        html = f"""<!DOCTYPE html><html><head><meta charset="utf-8"><style>{css}</style></head>
<body>{cfg['html']}</body></html>"""
        html_path = WORK / f"{name}.html"
        html_path.write_text(html, encoding="utf-8")
        png = d / "img.png"
        subprocess.run([CHROME, "--headless", "--disable-gpu", "--hide-scrollbars",
                        "--force-device-scale-factor=2", "--window-size=900,560",
                        f"--screenshot={png.as_posix()}", html_path.as_uri()],
                       capture_output=True, timeout=90)
        # GT：HTML 表格 + 纯文本
        (d / "gt_table.html").write_text(cfg["html"], encoding="utf-8")
        import re
        txt = re.sub(r"<[^>]+>", " ", cfg["html"])
        (d / "gt.txt").write_text(" ".join(txt.split()), encoding="utf-8")
        print(f"{name}: png={png.stat().st_size if png.exists() else 0} bytes")


if __name__ == "__main__":
    main()
