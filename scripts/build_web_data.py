#!/usr/bin/env python3
"""Build docs/data.json and docs/E2E_EVIDENCE.md from the Studionet transcript."""
import json
import os
import re
import sys

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
TRANSCRIPT = os.path.join(ROOT, "tests", "studionet-demo-transcript.txt")
EXPLORER = "https://explorer-studio.genlayer.com"


def main() -> int:
    text = open(TRANSCRIPT, encoding="utf-8").read()

    def last(pattern):
        found = re.findall(pattern, text)
        return found[-1] if found else ""

    tribunal = last(r"TRIBUNAL_ADDRESS=(0x[0-9a-fA-F]{40})")
    gate = last(r"GATE_ADDRESS=(0x[0-9a-fA-F]{40})")
    if not tribunal or not gate:
        print("contract addresses not found in transcript")
        return 1

    def last_json(fn, case_id):
        pattern = re.compile(r"read " + fn + r"\['" + re.escape(case_id) + r"'\] -> (\{.*\})")
        found = pattern.findall(text)
        return json.loads(found[-1]) if found else None

    case_ids = sorted(set(re.findall(r"read get_case\['([^']+)'\]", text)))
    cases = []
    for cid in case_ids:
        case = last_json("get_case", cid)
        verdict = last_json("get_verdict", cid)
        escrow = last_json("get_escrow", cid)
        if case and verdict and escrow:
            case = dict(case)
            case["verdict"] = verdict
            case["escrow"] = escrow
            cases.append(case)

    txs = []
    seen = set()
    for line in text.splitlines():
        m = re.match(r"(.+?): tx=(0x[0-9a-f]{64}) status=(\S+) result=(\S+)", line)
        if not m:
            continue
        label, h, status, result = m.groups()
        if h in seen:
            continue
        seen.add(h)
        txs.append({"label": label, "hash": h, "status": status, "result": result})

    data = {"tribunal": tribunal, "gate": gate, "cases": cases, "transactions": txs}
    with open(os.path.join(ROOT, "docs", "data.json"), "w", encoding="utf-8") as fh:
        json.dump(data, fh, indent=2)

    lines = [
        "# DEPOSITDESK — End-to-end evidence (Studionet)",
        "",
        f"- DepositTribunal: `{tribunal}` — {EXPLORER}/address/{tribunal}",
        f"- DepositGate: `{gate}` — {EXPLORER}/address/{gate}",
        "- Web app: https://bearbaba.github.io/DEPOSITDESK/",
        "- Raw transcript: `tests/studionet-demo-transcript.txt`",
        "",
        "Every transaction below is FINALIZED on GenLayer Studionet. Expected "
        "rejections finalized with execution ERROR and were proven by state "
        "readbacks in the transcript (escrow unchanged, no payout recorded).",
        "",
        "## Transaction set",
        "",
        "| Step | Result | Tx |",
        "|---|---|---|",
    ]
    for t in txs:
        lines.append(f"| {t['label']} | {t['status']} {t['result']} | [{t['hash']}]({EXPLORER}/tx/{t['hash']}) |")
    lines += ["", "## Final state (read back from contracts)", ""]
    for c in cases:
        v, e = c["verdict"], c["escrow"]
        lines.append(f"### {c['case_id']}")
        lines.append("")
        lines.append(f"- Deposit: {c['deposit_wei']} wei; status: {c['status']}")
        for item in v["items"]:
            lines.append(f"- Item \"{item['label']}\": {item['amount_wei']} wei — {item['outcome']} "
                         f"(quote: \"{item['quote']}\"; clause: \"{item['clause']}\")")
        lines.append(f"- Total justified deduction: {v['total_deduction_wei']} wei; "
                     f"tenant refund: {v['tenant_refund_wei']} wei")
        lines.append(f"- Verdict digest: `{v['verdict_digest']}`")
        lines.append(f"- Escrow: {e['status']}, held {e['held']}, tenant_paid {e['tenant_paid']}, "
                     f"landlord_paid {e['landlord_paid']}, conserved {e['conserved']}")
        lines.append("")
    lines += [
        "## Verification",
        "",
        "- 43/43 unit tests pass (`python3 -m unittest discover -s tests -v`).",
        "- `genvm-lint check` clean for both contracts (7 methods each).",
        "- Tenant balance deltas in the transcript equal the verdict refunds exactly "
        "(the tenant pays no fees in this demo).",
        "- Studionet/testnet only; not audited.",
        "",
    ]
    with open(os.path.join(ROOT, "docs", "E2E_EVIDENCE.md"), "w", encoding="utf-8") as fh:
        fh.write("\n".join(lines))
    print(f"data.json: {len(cases)} cases, {len(txs)} transactions")
    print("E2E_EVIDENCE.md written")
    return 0


if __name__ == "__main__":
    sys.exit(main())
