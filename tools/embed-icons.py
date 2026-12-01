# -*- coding: utf-8 -*-
"""Rebuild the embedded LOCAL_ICONS table in the userscript from iconlib/.

iconlib/ is the single source of truth: icons.json lists every entry and the file
it points at is embedded verbatim. Extras (cache-converted alternates such as the
demos image used for the bare host desmos.com) are re-encoded with PIL first.

    python tools/embed-icons.py            # rewrite the userscript in place
    python tools/embed-icons.py --check    # verify only; exit 1 when out of date
"""
import argparse
import base64
import io
import json
import os
import re
import sys

from PIL import Image

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
LIB = os.path.join(ROOT, "iconlib")
SCRIPT = os.path.join(ROOT, "nmtools-newtab-fix-2.1.2.user.js")

BLOCK_RE = re.compile(r"(\n    var LOCAL_ICONS = \{)[\s\S]*?(\n    \};\n)")
OPTIMIZE_OVER = 150 * 1024


def data_uri(path, fmt):
    raw = open(path, "rb").read()
    if fmt == "svg":
        return "data:image/svg+xml;base64," + base64.b64encode(raw).decode()
    return "data:image/png;base64," + base64.b64encode(raw).decode()


def optimized_png(path):
    """Lossless re-encode; only very large images get downsampled to 256 colours."""
    im = Image.open(path).convert("RGBA")
    buf = io.BytesIO()
    im.save(buf, "PNG", optimize=True)
    data = buf.getvalue()
    if len(data) > OPTIMIZE_OVER:
        buf = io.BytesIO()
        im.quantize(colors=256, method=Image.FASTOCTREE).save(buf, "PNG", optimize=True)
        data = buf.getvalue()
    return data, im.size


def build_rows():
    meta = json.load(open(os.path.join(LIB, "icons.json"), encoding="utf-8"))
    rows, missing = [], []
    for it in meta["icons"]:
        path = os.path.join(LIB, it["file"])
        if not os.path.exists(path):
            missing.append(it["file"])
            continue
        rows.append((it["host"], data_uri(path, it["format"]),
                     it.get("w", 0), it.get("h", 0), it["format"]))
    for e in meta.get("extra", []):
        path = os.path.join(LIB, "extra", e["file"])
        if not os.path.exists(path):
            missing.append("extra/" + e["file"])
            continue
        data, size = optimized_png(path)
        rows.append((e.get("host") or e["stem"].lower(),
                     "data:image/png;base64," + base64.b64encode(data).decode(),
                     size[0], size[1], "png"))
    if missing:
        sys.exit("missing files referenced by icons.json: " + ", ".join(missing))
    return rows


def table_of(rows):
    lines = []
    for host, uri, w, h, fmt in rows:
        if fmt == "svg":
            lines.append('      %s: { u: "%s", w: 0, h: 0, t: "svg" },' % (json.dumps(host), uri))
        else:
            lines.append('      %s: { u: "%s", w: %d, h: %d },' % (json.dumps(host), uri, w, h))
    return "\n    var LOCAL_ICONS = {\n" + "\n".join(lines) + "\n    };\n"


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--check", action="store_true", help="verify without writing")
    ap.add_argument("--script", default=SCRIPT, help="userscript to patch")
    args = ap.parse_args()

    rows = build_rows()
    table = table_of(rows)
    src = open(args.script, encoding="utf-8").read()
    m = BLOCK_RE.search(src)
    if not m:
        sys.exit("LOCAL_ICONS block not found in " + args.script)

    changed = m.group(0) != table

    if args.check:
        print(json.dumps({"script": args.script, "entries": len(rows),
                          "inSync": not changed}, ensure_ascii=False))
        return 0 if not changed else 1

    out = src
    if changed:
        out = src[:m.start()] + table + src[m.end():]
        open(args.script, "w", encoding="utf-8").write(out)
    print(json.dumps({"script": args.script, "entries": len(rows),
                      "rewritten": changed, "chars": len(out)},
                     ensure_ascii=False))
    return 0


if __name__ == "__main__":
    sys.exit(main())
