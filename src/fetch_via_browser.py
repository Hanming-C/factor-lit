#!/usr/bin/env python3
"""Fetch a JS-guarded article page through the local debug Chrome and print it to PDF.

Uses the CDP helper (cdp.py) against 127.0.0.1:9222, so the page is rendered with a
real browser (bypasses simple JS anti-bot challenges) and saved as a printable PDF.
"""
from __future__ import annotations

import base64
import sys
import time
from pathlib import Path

sys.path.insert(0, "/Users/hanmingcui/.hermes/cache/scratch")
from cdp import Chrome  # noqa: E402


def print_pdf(url: str, out: str, wait: float = 8.0, scale: float = 1.0) -> dict:
    c = Chrome(9222)
    print("chrome:", c.version()["Browser"])
    p = c.new_page()
    p.navigate(url, timeout=45)
    p.wait_ready(25)
    time.sleep(wait)  # let the anti-bot JS settle and fonts load
    title = p.eval("document.title")
    txt_len = p.eval("document.body ? document.body.innerText.length : 0")
    r = p.send("Page.printToPDF", printBackground=True, paperWidth=8.27, paperHeight=11.69,
               marginTop=0.4, marginBottom=0.4, marginLeft=0.4, marginRight=0.4,
               scale=scale, preferCSSPageSize=False)
    data = base64.b64decode(r["data"])
    Path(out).write_bytes(data)
    p.close()
    return {"title": title, "text_len": txt_len, "bytes": len(data), "out": out}


if __name__ == "__main__":
    url, out = sys.argv[1], sys.argv[2]
    print(print_pdf(url, out))
