# -*- coding: utf-8 -*-
"""Sync icons from a Chrome png folder into iconlib/ (the folder is the source of truth).

    python tools/sync-from-folder.py                 # default: Chrome's Application/png
    python tools/sync-from-folder.py <SOURCE_DIR>

Mapping:
  <host>.png                -> iconlib/png/<host>.png      (host entry; wins over cache files)
  <stem>-cache.png          -> iconlib/extra/<stem>-cache-<maxside>.png (alternate entry)
  <stem>-cache-<N>.png      -> same canonical name as above

Only PNGs whose longest side is >= 64 px are taken; anything smaller (which would look
blurry at the site's 30x30 CSS render size) is skipped and reported.
"""
import io
import json
import os
import re
import shutil
import sys

from PIL import Image

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
LIB = os.path.join(ROOT, "iconlib")
SRC = sys.argv[1] if len(sys.argv) > 1 else r"C:\Program Files\Google\Chrome\Application\png"
MIN_SIDE = 64
CACHE_RE = re.compile(r"^(.+)-cache(?:-\d+)?$", re.I)


def main():
    if not os.path.isdir(SRC):
        sys.exit("source folder not found: " + SRC)
    meta_path = os.path.join(LIB, "icons.json")
    meta = json.load(open(meta_path, encoding="utf-8"))
    by_host = {it["host"]: it for it in meta["icons"]}
    extras = {e["stem"].lower(): e for e in meta.get("extra", [])}

    synced, skipped = [], []
    for fn in sorted(os.listdir(SRC)):
        path = os.path.join(SRC, fn)
        if not os.path.isfile(path) or not fn.lower().endswith(".png"):
            continue
        stem = fn[:-4]
        is_cache = bool(CACHE_RE.match(stem))
        try:
            im = Image.open(path)
            im.load()
            w, h = im.size
        except Exception as exc:
            skipped.append({"file": fn, "reason": "decode failed: %s" % exc})
            continue
        if max(w, h) < MIN_SIDE:
            skipped.append({"file": fn, "reason": "below %dpx" % MIN_SIDE})
            continue
        if is_cache:
            # Cache-converted alternates stay out of png/ so a host-named file always wins.
            name = "%s-cache-%d.png" % (CACHE_RE.match(stem).group(1).lower(), max(w, h))
            os.makedirs(os.path.join(LIB, "extra"), exist_ok=True)
            shutil.copyfile(path, os.path.join(LIB, "extra", name))
            prefix = name.rsplit("-cache-", 1)[0]
            entry = dict(extras.get(prefix) or {})
            entry.update({"file": name, "stem": prefix, "w": w, "h": h,
                          "bytes": os.path.getsize(path),
                          "note": "cache-converted alternate; host-named file takes precedence"})
            extras[prefix] = entry
            continue
        host = stem.lower()
        dst = os.path.join(LIB, "png", host + ".png")
        shutil.copyfile(path, dst)
        entry = by_host.get(host) or {"host": host, "label": host, "page": "https://" + host + "/"}
        entry.update({"file": "png/" + host + ".png", "format": "png", "w": w, "h": h,
                      "bytes": os.path.getsize(dst), "source": "folder", "origin": path,
                      "score": max(w, h), "gate": "pass"})
        by_host[host] = entry
        synced.append(host)

    meta["icons"] = sorted(by_host.values(), key=lambda x: x["host"].lower())
    meta["total"] = len(meta["icons"])
    meta["extra"] = sorted(extras.values(), key=lambda e: e["stem"])
    meta["syncedFrom"] = SRC
    json.dump(meta, open(meta_path, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print(json.dumps({"synced": len(synced), "hosts": sorted(synced),
                      "extra": [e["file"] for e in meta["extra"]], "skipped": skipped,
                      "total": meta["total"]}, ensure_ascii=False))


if __name__ == "__main__":
    main()
