"""DEPOSITDESK Studionet deploy + full demo (07/12/2026).

Muse wallet is operator + landlord; tenant of record is Pham's main address
(never signs; operator submits tenant evidence on the tenant's behalf, and
the tenant refund is a passive receipt). A second pre-existing demo wallet
acts as an unrelated third party for the wrong-role release attempt. Every
write waits for finalization; expected rejections are recorded with real
receipt status and proven by state readbacks. Adjudication retries only
while no verdict is recorded (MAJORITY_DISAGREE leaves status OPEN).
"""
import json
import os
import sys
import time

from genlayer_py import create_account, create_client
from genlayer_py.chains import studionet

KEY_PATH = os.path.expanduser("~/.local/share/open-math/muse-agent.key")
KEY2_PATH = os.path.expanduser("~/.local/share/open-math/muse-agent2.key")
EXPECTED = "0x5ca25dEE4373049BC99767Ea64644FC97a2b9CF0"
EXPECTED2 = "0xFC9eD9C21195177759Ff17cf8B89E16C8599401b"
TENANT = "0x4c7cb73ac8f8999af21cfc9ff4cf2333a9508dcb"  # Pham main, tenant of record, never signs
DEPOSIT_A = 50_000_000_000_000_000
DEPOSIT_B = 30_000_000_000_000_000
RUBRIC = (
    "Deposit deductions are justified only for damage beyond normal wear "
    "documented in the handover brief and supported by a repair invoice or "
    "dated photo evidence in the landlord evidence. Cleaning deductions "
    "require evidence that the unit was returned dirtier than the handover "
    "condition. Normal wear is not deductible."
)
HANDOVER_A = (
    "Move-in handover 2024-03-01: living-room wall freshly painted white, no "
    "marks. Kitchen and bathroom professionally cleaned. Tenancy length 24 months."
)
LANDLORD_A = (
    "DEDUCTION 1: repaint living-room wall | 20000000000000000 wei. Move-out "
    "photo set P-114 shows black scuff marks across the living-room wall; "
    "painter invoice INV-778 total 20000000000000000 wei. "
    "DEDUCTION 2: deep cleaning | 15000000000000000 wei. The unit needed deep "
    "cleaning at move-out."
)
TENANT_A = (
    "The scuff marks came from moving furniture on the last day; I accept the "
    "wall needs repainting. The unit was cleaned before handover: bathroom and "
    "kitchen wiped, floors mopped; no photos of dirt were provided."
)
HANDOVER_B = (
    "Move-in handover 2025-01-15: walls clean, appliances working, unit "
    "professionally cleaned. Bedroom carpet has a light stain near the door, "
    "recorded at move-in."
)
LANDLORD_B = (
    "DEDUCTION 1: carpet stain removal | 10000000000000000 wei. A stain was "
    "found on the bedroom carpet at move-out; cleaning quote CQ-55 total "
    "10000000000000000 wei."
)
TENANT_B = (
    "The bedroom carpet stain near the door is recorded in the move-in "
    "handover brief as pre-existing. Move-out photos T-201 show the same "
    "stain unchanged, and the unit was returned cleaned."
)
ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")


def load_account(path, expected):
    with open(path, "r", encoding="utf-8") as fh:
        key = fh.read().strip()
    acct = create_account(key)
    assert acct.address.lower() == expected.lower(), f"wallet mismatch: {acct.address}"
    return acct


def main() -> int:
    account = load_account(KEY_PATH, EXPECTED)
    stranger = load_account(KEY2_PATH, EXPECTED2)
    me = account.address
    client = create_client(chain=studionet, account=account)
    stranger_client = create_client(chain=studionet, account=stranger)
    log = []

    def note(line):
        print(line, flush=True)
        log.append(line)

    def wait_final(tx):
        for attempt in range(12):
            try:
                return client.wait_for_transaction_receipt(tx, wait_until="finalized", retries=300)
            except Exception as e:
                print(f"wait retry {attempt+1} for {tx}: {str(e)[:120]}", flush=True)
                time.sleep(10)
        raise RuntimeError(f"could not confirm finalization of {tx}")

    def fees():
        est = client.estimate_transaction_fees()
        return {"distribution": est["distribution"], "feeValue": est["feeValue"]}

    def write(label, addr, fn, args, value=0, who=None):
        nonlocal client, stranger_client
        use_client = stranger_client if who == "stranger" else client
        use_account = stranger if who == "stranger" else account
        last = None
        for attempt in range(10):
            try:
                tx = use_client.write_contract(address=addr, function_name=fn, args=args,
                                               account=use_account, value=value, fees=fees())
                break
            except Exception as e:
                last = e
                if "NonceTooLow" in str(e) or "nonce" in str(e).lower():
                    note(f"{label}: nonce contention, retry {attempt+1}")
                    time.sleep(8)
                    if who == "stranger":
                        stranger_client = create_client(chain=studionet, account=stranger)
                        use_client = stranger_client
                    else:
                        client = create_client(chain=studionet, account=account)
                        use_client = client
                    continue
                raise
        else:
            raise RuntimeError(f"write failed after nonce retries: {last}")
        receipt = wait_final(tx)
        note(f"{label}: tx={tx} status={receipt.get('status')} result={receipt.get('result')}")
        return tx, receipt

    def read(addr, fn, args):
        out = client.read_contract(address=addr, function_name=fn, args=args, account=account)
        note(f"read {fn}{args} -> {out}")
        return out

    def balance(addr):
        from eth_utils import to_checksum_address
        bal = client.get_balance(to_checksum_address(addr))
        note(f"balance {addr} -> {bal}")
        return int(bal)

    def deploy(label, path, args):
        with open(path, "r", encoding="utf-8") as fh:
            code = fh.read()
        tx = client.deploy_contract(code=code, account=account, args=args, fees=fees())
        receipt = wait_final(tx)
        note(f"{label}: tx={tx} status={receipt.get('status')} result={receipt.get('result')}")
        addr = receipt.get("to_address") or receipt.get("recipient")
        if not addr:
            raise RuntimeError(f"deployed address not found for {label}")
        return addr, tx

    note(f"wallet: {me}")
    note(f"stranger wallet: {stranger.address}")
    tribunal = os.environ.get("DEPOSITDESK_TRIBUNAL", "").strip()
    gate = os.environ.get("DEPOSITDESK_GATE", "").strip()
    if tribunal and gate:
        note(f"reusing deployed tribunal {tribunal} gate {gate}")
    else:
        tribunal, t_tx = deploy("deploy tribunal",
                                os.path.join(ROOT, "contracts", "DepositTribunal.py"), [])
        gate, g_tx = deploy("deploy gate",
                            os.path.join(ROOT, "contracts", "DepositGate.py"), [tribunal])
        note(f"TRIBUNAL_ADDRESS={tribunal}")
        note(f"GATE_ADDRESS={gate}")
        note(f"TRIBUNAL_DEPLOY_TX={t_tx}")
        note(f"GATE_DEPLOY_TX={g_tx}")
    read(tribunal, "get_protocol_version", [])
    read(gate, "get_bindings", [])

    def get_case(cid):
        out = read(tribunal, "get_case", [cid])
        return json.loads(out) if out else None

    def get_verdict(cid):
        out = read(tribunal, "get_verdict", [cid])
        return json.loads(out) if out else None

    def get_escrow(cid):
        out = read(gate, "get_escrow", [cid])
        return json.loads(out) if out else None

    def adjudicate(cid):
        for attempt in range(1, 7):
            write(f"adjudicate {cid} attempt {attempt}", tribunal, "adjudicate", [cid])
            verdict = get_verdict(cid)
            if verdict:
                note(f"{cid} verdict: total_deduction={verdict['total_deduction_wei']} "
                     f"refund={verdict['tenant_refund_wei']} digest={verdict['verdict_digest']}")
                for item in verdict["items"]:
                    note(f"{cid} item: {item['label']} amount={item['amount_wei']} "
                         f"outcome={item['outcome']} quote={item['quote']!r}")
                return verdict
            note(f"{cid} no verdict yet after attempt {attempt}")
        raise RuntimeError(f"adjudication never produced a verdict for {cid}")

    # ---- Case A: partial justified deduction ---------------------------------
    cid_a = os.environ.get("CASE_A_ID", "depositdesk-a")
    if not get_case(cid_a):
        write("open case A", tribunal, "open_case",
              [cid_a, me, TENANT, DEPOSIT_A, RUBRIC, HANDOVER_A])
    case_a = get_case(cid_a)
    if not get_escrow(cid_a):
        write("fund case A deposit", gate, "fund_deposit", [cid_a], value=DEPOSIT_A)
    get_escrow(cid_a)
    if not case_a["landlord_evidence"]:
        write("landlord evidence A", tribunal, "submit_evidence", [cid_a, "landlord", LANDLORD_A])
    case_a = get_case(cid_a)
    if not case_a["tenant_evidence"]:
        write("tenant evidence A (operator on behalf)", tribunal, "submit_evidence",
              [cid_a, "tenant", TENANT_A])
    verdict_a = get_verdict(cid_a)
    if not verdict_a:
        write("release A before verdict (expect rejection)", gate, "release",
              [cid_a, "0" * 64])
        get_escrow(cid_a)
        verdict_a = adjudicate(cid_a)
    escrow_a = get_escrow(cid_a)
    if escrow_a["status"] == "FUNDED":
        write("release A wrong digest (expect rejection)", gate, "release",
              [cid_a, "0" * 64])
        write("release A by stranger (expect rejection)", gate, "release",
              [cid_a, verdict_a["verdict_digest"]], who="stranger")
        get_escrow(cid_a)
        tenant_before = balance(TENANT)
        write("release A", gate, "release", [cid_a, verdict_a["verdict_digest"]])
        tenant_after = balance(TENANT)
        note(f"tenant balance delta A: {tenant_after - tenant_before} "
             f"(expected refund {verdict_a['tenant_refund_wei']})")
        write("release A replay (expect rejection)", gate, "release",
              [cid_a, verdict_a["verdict_digest"]])
    get_escrow(cid_a)
    read(gate, "get_payouts", [cid_a])

    # ---- Case B: zero deduction, full refund ----------------------------------
    cid_b = os.environ.get("CASE_B_ID", "depositdesk-b")
    if not get_case(cid_b):
        write("open case B", tribunal, "open_case",
              [cid_b, me, TENANT, DEPOSIT_B, RUBRIC, HANDOVER_B])
    case_b = get_case(cid_b)
    if not get_escrow(cid_b):
        write("fund case B wrong amount (expect rejection)", gate, "fund_deposit",
              [cid_b], value=DEPOSIT_B - 10_000_000_000_000_000)
        write("fund case B deposit", gate, "fund_deposit", [cid_b], value=DEPOSIT_B)
    get_escrow(cid_b)
    if not case_b["landlord_evidence"]:
        write("landlord evidence B", tribunal, "submit_evidence", [cid_b, "landlord", LANDLORD_B])
    case_b = get_case(cid_b)
    if not case_b["tenant_evidence"]:
        write("tenant evidence B (operator on behalf)", tribunal, "submit_evidence",
              [cid_b, "tenant", TENANT_B])
    verdict_b = get_verdict(cid_b)
    if not verdict_b:
        verdict_b = adjudicate(cid_b)
    if int(verdict_b["total_deduction_wei"]) != 0:
        raise RuntimeError(f"case B expected zero deduction, got {verdict_b['total_deduction_wei']}")
    escrow_b = get_escrow(cid_b)
    if escrow_b["status"] == "FUNDED":
        tenant_before = balance(TENANT)
        write("release B full refund", gate, "release", [cid_b, verdict_b["verdict_digest"]])
        tenant_after = balance(TENANT)
        note(f"tenant balance delta B: {tenant_after - tenant_before} "
             f"(expected refund {verdict_b['tenant_refund_wei']})")
    get_escrow(cid_b)
    read(gate, "get_payouts", [cid_b])
    read(tribunal, "get_stats", [])
    read(gate, "get_stats", [])

    out_path = os.path.join(ROOT, "tests", "studionet-demo-transcript.txt")
    with open(out_path, "w", encoding="utf-8") as fh:
        fh.write("\n".join(log) + "\n")
    note(f"transcript: {out_path}")
    note(f"TRIBUNAL_ADDRESS={tribunal}")
    note(f"GATE_ADDRESS={gate}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
