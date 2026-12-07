#!/usr/bin/env python3
"""Capture Studio Explorer screenshots for DEPOSITDESK demo txs.

Reads tx hashes from tests/studionet-demo-transcript.txt, opens each tx page
through the local CONNECT forwarder (127.0.0.1:8899), verifies FINALIZED
markers in page text, and saves PNGs under screenshots/.
Run with ~/workspace/genlayer/shot-venv/bin/python.
"""
import os
import re
import sys

from playwright.sync_api import sync_playwright

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
EXPLORER = "https://explorer-studio.genlayer.com"


def parse_transcript():
    path = os.path.join(ROOT, "tests", "studionet-demo-transcript.txt")
    text = open(path, encoding="utf-8").read()
    picks = {}
    patterns = {
        "01-explorer-deploy-tribunal": r"deploy tribunal: tx=(0x[0-9a-f]{64})",
        "02-explorer-adjudicate-a": r"adjudicate depositdesk-a attempt \d+: tx=(0x[0-9a-f]{64})",
        "03-explorer-release-a": r"release A: tx=(0x[0-9a-f]{64})",
        "04-explorer-double-release-error": r"release A replay \(expect rejection\): tx=(0x[0-9a-f]{64})",
        "05-explorer-release-before-verdict-error": r"release A before verdict \(expect rejection\): tx=(0x[0-9a-f]{64})",
        "06-explorer-release-b": r"release B full refund: tx=(0x[0-9a-f]{64})",
    }
    for name, pat in patterns.items():
        found = re.findall(pat, text)
        if found:
            picks[name] = found[-1]  # adjudicate: last attempt produced the verdict
    gate = re.findall(r"GATE_ADDRESS=(0x[0-9a-fA-F]{40})", text)
    return picks, (gate[-1] if gate else "")


def main():
    picks, gate = parse_transcript()
    print("picks:", picks, "gate:", gate)
    targets = [(name, f"{EXPLORER}/tx/{tx}") for name, tx in sorted(picks.items())]
    if gate:
        targets.append(("07-explorer-gate-contract", f"{EXPLORER}/address/{gate}"))
    os.makedirs(os.path.join(ROOT, "screenshots"), exist_ok=True)
    with sync_playwright() as p:
        browser = p.chromium.launch(
            proxy={"server": "http://127.0.0.1:8899"},
            args=["--no-sandbox"],
        )
        ctx = browser.new_context(ignore_https_errors=True, viewport={"width": 1400, "height": 1000})
        page = ctx.new_page()
        for name, url in targets:
            page.goto(url, wait_until="domcontentloaded", timeout=90000)
            page.wait_for_timeout(5000)
            body = page.inner_text("body")
            markers = [m for m in ("FINALIZED", "FINISHED_WITH_RETURN", "FINISHED_WITH_ERROR",
                                   "MAJORITY_AGREE", "ERROR") if m in body.upper()]
            out = os.path.join(ROOT, "screenshots", f"{name}.png")
            page.screenshot(path=out, full_page=False)
            print(f"{name}: {url} markers={markers} -> {out}")
        browser.close()
    return 0


if __name__ == "__main__":
    sys.exit(main())
