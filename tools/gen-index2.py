# -*- coding: utf-8 -*-
"""Rebuild iconlib/index.html : self-contained table with thumbnails + sharpness columns."""
import base64, html, json, os

ICONLIB = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "iconlib")
meta = json.load(open(os.path.join(ICONLIB, "icons.json"), encoding="utf-8"))
rows = []
for it in meta["icons"]:
    b = open(os.path.join(ICONLIB, it["file"]), "rb").read()
    mime = "image/svg+xml" if it["format"] == "svg" else "image/png"
    uri = "data:%s;base64,%s" % (mime, base64.b64encode(b).decode())
    size = "%dx%d" % (it["w"], it["h"]) if it["format"] == "png" else "SVG"
    rows.append(
        "<tr><td><img src='%s' alt=''></td><td><b>%s</b><br><span class=dim>%s</span></td>"
        "<td>%s</td><td>%s</td><td>%s</td><td>%d B</td></tr>" % (
            uri, html.escape(it["label"]), html.escape(it["host"]), size, it["source"],
            html.escape(it["origin"][:78]), it["bytes"]))
dropped = "".join("<li><b>%s</b> <span class=dim>%s</span> — %s</li>" % (
    html.escape(d["host"]), html.escape(d.get("label") or ""), html.escape(d["reason"])) for d in meta["dropped"])
doc = """<!doctype html><html lang=zh><meta charset=utf-8><title>牛马工具图标库</title>
<style>
body{font:14px/1.6 -apple-system,"Segoe UI",system-ui,sans-serif;margin:24px;color:#1f2430;background:#f7f8fb}
h1{font-size:20px;margin:0 0 4px}p.dim,span.dim,.dim{color:#8a90a2;font-size:12px}
table{border-collapse:collapse;background:#fff;box-shadow:0 1px 4px rgba(0,0,0,.08);border-radius:8px;overflow:hidden}
th,td{padding:8px 12px;border-bottom:1px solid #eef0f6;text-align:left;vertical-align:middle}
th{background:#f2f4fa;font-weight:600;font-size:13px}
td img{width:30px;height:30px;object-fit:contain;border-radius:8px;background:#eef1f8}
ul{background:#fff;padding:12px 24px;border-radius:8px;box-shadow:0 1px 4px rgba(0,0,0,.08)}
</style>
<h1>牛马工具新标签页 · 本地图标库</h1>
<p class=dim>内嵌 %d 张（全部 ≥%dpx 或矢量）· 丢弃 %d 个（线上取不到大图，交还运行时链路）· 生成于 %s</p>
<table><tr><th>图标</th><th>收藏</th><th>尺寸</th><th>来源级别</th><th>原始地址</th><th>体积</th></tr>%s</table>
%s
</html>""" % (meta["total"], meta["minScore"], len(meta["dropped"]), html.escape(str(meta.get("generatedAt", ""))),
             "".join(rows), ("<h1 style='font-size:16px;margin-top:28px'>丢弃（不内嵌）</h1><ul>%s</ul>" % dropped) if dropped else "")
open(os.path.join(ICONLIB, "index.html"), "w", encoding="utf-8").write(doc)
print(json.dumps({"index": len(doc), "rows": len(rows), "dropped": len(meta["dropped"])}))
