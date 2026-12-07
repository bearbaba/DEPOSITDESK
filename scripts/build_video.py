#!/usr/bin/env python3
"""Build DEPOSITDESK demo video (hook -> problem -> design -> real explorer
demo -> verification -> close). Real Studio Explorer screenshots with
full-hash overlay captions; Muse TTS natural voice + burned subtitles.
Run with portal-venv python. Requires screenshots + transcript.
"""
import asyncio
import json
import os
import re
import subprocess
import sys

from PIL import Image, ImageDraw, ImageFont

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
WORK = "/tmp/depositdesk-video"
os.makedirs(WORK, exist_ok=True)
W, H = 1280, 720
BG = (13, 20, 38)
FG = (232, 238, 252)
ACC = (140, 200, 255)
GOLD = (255, 220, 120)
GREEN = (150, 240, 170)


def tx_of(pattern):
    text = open(os.path.join(ROOT, "tests", "studionet-demo-transcript.txt"), encoding="utf-8").read()
    found = re.findall(pattern, text)
    return found[-1] if found else "0x…"


ADJ_A_TX = tx_of(r"adjudicate depositdesk-a attempt \d+: tx=(0x[0-9a-f]{64})")
REL_A_TX = tx_of(r"release A: tx=(0x[0-9a-f]{64})")
REPLAY_TX = tx_of(r"release A replay \(expect rejection\): tx=(0x[0-9a-f]{64})")
EARLY_TX = tx_of(r"release A before verdict \(expect rejection\): tx=(0x[0-9a-f]{64})")
REL_B_TX = tx_of(r"release B full refund: tx=(0x[0-9a-f]{64})")


def font(sz, bold=True):
    p = "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf" if bold else "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"
    return ImageFont.truetype(p, sz)


def wrap(d, text, f, maxw):
    words, lines, cur = text.split(), [], ""
    for w in words:
        t = (cur + " " + w).strip()
        if d.textlength(t, font=f) <= maxw:
            cur = t
        else:
            lines.append(cur)
            cur = w
    if cur:
        lines.append(cur)
    return lines


def subtitle_bar(d, subtitle):
    d.rectangle([0, H - 124, W, H], fill=(0, 0, 0))
    sf = font(29)
    lines = wrap(d, subtitle, sf, W - 120)
    if len(lines) > 3:
        sf = font(23)
        lines = wrap(d, subtitle, sf, W - 120)[:4]
        sy = H - 118
        for l in lines:
            d.text((60, sy), l, font=sf, fill=(255, 255, 255))
            sy += 29
        return
    sy = H - 112
    for l in lines:
        d.text((60, sy), l, font=sf, fill=(255, 255, 255))
        sy += 37


def text_frame(idx, title, body_lines, subtitle, logo=False):
    img = Image.new("RGB", (W, H), BG)
    d = ImageDraw.Draw(img)
    y = 56
    if logo:
        lg = Image.open(os.path.join(ROOT, "depositdesk-logo.png")).convert("RGBA")
        lg.thumbnail((300, 300))
        img.paste(lg, (80, 90), lg)
        y = 110
        d.text((430, y), "DEPOSITDESK", font=font(58), fill=FG); y += 80
        d.text((430, y), "Rental-Deposit Adjudication", font=font(32), fill=ACC); y += 70
        d.text((430, y), "Verdicts that release deposits — once", font=font(32), fill=GOLD); y += 56
        d.text((430, y), "43/43 tests  ·  GenLayer Studionet", font=font(30), fill=FG)
    else:
        d.text((60, y), title, font=font(44), fill=GOLD); y += 76
        f = font(31, bold=False)
        for line in body_lines:
            color = GREEN if line.startswith("+") else FG
            for wl in wrap(d, line, f, W - 120):
                d.text((60, y), wl, font=f, fill=color)
                y += 45
            y += 6
    subtitle_bar(d, subtitle)
    path = os.path.join(WORK, f"frame{idx}.png")
    img.save(path)
    return path


def shot_frame(idx, title, shot_name, caption_lines, subtitle, crop_frac=0.62):
    img = Image.new("RGB", (W, H), BG)
    d = ImageDraw.Draw(img)
    d.text((40, 18), title, font=font(34), fill=GOLD)
    shot = Image.open(os.path.join(ROOT, "screenshots", shot_name)).convert("RGB")
    sw, sh = shot.size
    shot = shot.crop((0, 0, sw, int(sh * crop_frac)))
    cf = font(22, bold=False)
    cap_h = len(caption_lines) * 30
    box_w = W - 80
    box_h = (H - 124) - 66 - 14 - cap_h - 10
    shot.thumbnail((box_w, box_h), Image.LANCZOS)
    x = (W - shot.width) // 2
    y = 66
    img.paste(shot, (x, y))
    d.rectangle([x - 2, y - 2, x + shot.width + 2, y + shot.height + 2], outline=ACC, width=2)
    cy = y + shot.height + 14
    for line in caption_lines:
        color = GREEN if line.startswith("+") else FG
        d.text((40, cy), line, font=cf, fill=color)
        cy += 30
    subtitle_bar(d, subtitle)
    path = os.path.join(WORK, f"frame{idx}.png")
    img.save(path)
    return path


SCENES = [
    ("text", "", [], "DEPOSITDESK. The tenancy ended, the wall has scuff marks, and both sides want the deposit. Who decides what is fair, and who guards the money?", True),
    ("text", "The problem", ["Deposit disputes are subjective:", "damage, or normal wear?", "Does the cleaning claim have evidence?", "And the deposit sits with one side,", "released on trust alone."], "Deposit disputes are subjective. Damage, or normal wear? Does the cleaning claim have evidence? And the deposit sits with one side, released on trust alone.", False),
    ("text", "The design", ["Rubric + handover brief sealed on-chain", "Both sides submit evidence briefs", "Validators judge every deduction item", "Quotes and clauses must match verbatim", "Gate releases the deposit exactly once"], "The lease rubric and handover brief are sealed on-chain. Both sides submit evidence. Validators judge every deduction item, grounded in verbatim quotes. Then a gate releases the deposit exactly once, against the verdict digest.", False),
    ("shot", "Real demo — consensus verdict, Case A", "02-explorer-adjudicate-a.png",
     ["+ adjudicate tx FINALIZED — partial deduction", ADJ_A_TX, "Wall repaint JUSTIFIED · cleaning UNJUSTIFIED"],
     "Live on Studionet, Case A: validators agree the wall repaint is justified by photos and an invoice, while the cleaning claim has no evidence. Partial deduction.", 0.62),
    ("shot", "Real demo — deposit released once", "03-explorer-release-a.png",
     ["+ release tx FINALIZED — split paid", REL_A_TX, "Tenant refund verified by balance delta"],
     "The gate releases the deposit: tenant refund and landlord deduction in one transaction, conservation asserted. The tenant balance delta matches the refund exactly.", 0.62),
    ("shot", "Real demo — replay rejected", "04-explorer-double-release-error.png",
     ["+ second release — rejected on-chain", REPLAY_TX, "Escrow already settled; held = 0"],
     "Releasing a second time is rejected. The escrow was zeroed before any money moved, so there is nothing left to pay twice.", 0.62),
    ("shot", "Real demo — release before verdict rejected", "05-explorer-release-before-verdict-error.png",
     ["+ early release — rejected on-chain", EARLY_TX, "No verdict, no payout"],
     "Trying to release before any verdict exists is also rejected. No verdict, no payout — and wrong digests and strangers are turned away the same way.", 0.62),
    ("shot", "Real demo — full refund, Case B", "06-explorer-release-b.png",
     ["+ release tx FINALIZED — full refund", REL_B_TX, "Stain was pre-existing at move-in"],
     "Case B: the carpet stain was recorded in the move-in handover brief. Validators judge the deduction unjustified, and the tenant receives the full deposit back.", 0.62),
    ("text", "Verification", ["+ 43/43 unit tests pass", "+ genvm-lint clean: 2 contracts, 7 methods each", "+ Live negatives: early release, wrong amount,", "  wrong digest, stranger, double-release", "+ Conservation asserted on every write"], "Verification: forty-three tests pass, both contracts lint clean, and every negative path was exercised live on Studionet. Conservation is asserted on every write.", False),
    ("text", "Honest scope", ["Testnet demonstration, not audited.", "Tenant of record never signs:", "evidence submitted on their behalf,", "refund verified by balance delta.", "No real tenancy or money."], "Honest scope: testnet only, not audited. The tenant of record never signs; their evidence is submitted on their behalf and the refund is verified by balance delta. No real tenancy or money is involved.", False),
    ("text", "", [], "DEPOSITDESK: subjective deposit verdicts, deterministic one-time settlement. The full transaction trail, tests and web app are in the repository.", True),
]


async def tts(text, out):
    import time
    if os.path.exists(out) and os.path.getsize(out) > 10000:
        try:
            if dur(out) > 1:
                return
        except Exception:
            pass
    last = None
    for attempt in range(4):
        r = subprocess.run(["/opt/hatch/bin/tts", "--text", text, "--output", out],
                           capture_output=True, text=True)
        if r.returncode == 0 and os.path.exists(out) and os.path.getsize(out) > 10000:
            return
        last = r
        print(f"tts retry {attempt+1} for {out}: {(r.stderr or r.stdout)[-200:]}")
        time.sleep(6)
    raise RuntimeError(f"tts failed for {out}: {(last.stderr or last.stdout)[-300:]}")


def dur(path):
    r = subprocess.run(["ffprobe", "-v", "quiet", "-show_entries", "format=duration",
                        "-of", "json", path], capture_output=True, text=True)
    return float(json.loads(r.stdout)["format"]["duration"])


async def main():
    for name in ["02-explorer-adjudicate-a.png", "03-explorer-release-a.png",
                 "04-explorer-double-release-error.png",
                 "05-explorer-release-before-verdict-error.png",
                 "06-explorer-release-b.png"]:
        p = os.path.join(ROOT, "screenshots", name)
        if not os.path.exists(p):
            print(f"MISSING screenshot: {p} — run scripts/capture_explorer.py first")
            sys.exit(1)
    segs = []
    for i, scene in enumerate(SCENES):
        kind = scene[0]
        if kind == "text":
            _, title, body, sub, logo = scene
            frame = text_frame(i, title, body, sub, logo)
        else:
            _, title, shot, captions, sub, crop = scene
            frame = shot_frame(i, title, shot, captions, sub, crop)
        audio = os.path.join(WORK, f"audio{i}.mp3")
        await tts(sub, audio)
        d = dur(audio) + 1.7
        seg = os.path.join(WORK, f"seg{i}.mp4")
        subprocess.run(["ffmpeg", "-y", "-loop", "1", "-i", frame, "-i", audio, "-t", str(d),
                        "-c:v", "libx264", "-pix_fmt", "yuv420p", "-r", "30", "-c:a", "aac",
                        "-shortest", seg], check=True, capture_output=True)
        segs.append(seg)
        print(f"scene {i} ({kind}): {d:.1f}s")
    lst = os.path.join(WORK, "list.txt")
    open(lst, "w").write("".join(f"file '{s}'\n" for s in segs))
    out = os.path.join(ROOT, "video", "depositdesk-demo.mp4")
    os.makedirs(os.path.dirname(out), exist_ok=True)
    subprocess.run(["ffmpeg", "-y", "-f", "concat", "-safe", "0", "-i", lst, "-c", "copy", out],
                   check=True, capture_output=True)
    total = dur(out)
    print("video:", out, "duration:", total, "size:", os.path.getsize(out))
    marks = [(2, "video-check-open"), (45, "video-check-demo"), (75, "video-check-negative"),
             (max(total - 4, 1), "video-check-close")]
    for t, name in marks:
        subprocess.run(["ffmpeg", "-y", "-ss", str(t), "-i", out, "-frames:v", "1",
                        os.path.join(ROOT, "screenshots", f"{name}.png")],
                       check=True, capture_output=True)
        print("check frame:", name, "at", t)


if __name__ == "__main__":
    asyncio.run(main())
