# v0.2.16
# { "Depends": "py-genlayer:1jb45aa8ynh2a9c9xn3b7qqh8sm5q93hwfp7jqmwsfhh8jpz09h6" }
"""DEPOSITDESK gate — one-time rental-deposit release bound to a tribunal verdict.

The landlord funds the exact deposit of a DepositTribunal case in test GEN.
The gate re-derives the verdict digest from the tribunal's public case and
verdict records and releases the deposit exactly once against that digest:
the tenant receives deposit minus justified deductions, the landlord receives
the justified deductions. Release is zero-before-transfer — the escrow is
marked released and its held balance zeroed in storage before any GEN moves —
and conservation (tenant_paid + landlord_paid + held == deposit) is asserted
on every write, so a second release, a stale digest, a release before any
verdict, or a release by an unrelated account all revert with the escrow
untouched.
"""
from genlayer import *
import hashlib
import json
from datetime import datetime, timezone

PROTOCOL = "depositdesk-gate-v1"
TRIBUNAL_PROTOCOL = "depositdesk-tribunal-v1"


def _now() -> int:
    raw = None
    try:
        raw = gl.message_raw.get("datetime")
    except Exception:
        raw = None
    if raw:
        text = str(raw).strip()
        if text.endswith("Z"):
            text = text[:-1] + "+00:00"
        try:
            parsed = datetime.fromisoformat(text)
            if parsed.tzinfo is None:
                parsed = parsed.replace(tzinfo=timezone.utc)
            return int(parsed.timestamp())
        except Exception:
            pass
    return int(datetime.now(timezone.utc).timestamp())


def _sender() -> str:
    return gl.message.sender_address.as_hex.lower()


def _digest(payload: dict) -> str:
    return hashlib.sha256(
        json.dumps(payload, sort_keys=True, separators=(",", ":")).encode("utf-8")
    ).hexdigest()


@gl.contract_interface
class TribunalAPI:
    class View:
        def get_case(self, case_id: str) -> str: ...
        def get_verdict(self, case_id: str) -> str: ...
        def get_protocol_version(self) -> str: ...

    class Write:
        pass


@gl.evm.contract_interface
class _Payee:
    class View:
        pass

    class Write:
        pass


def _send_gen(recipient: Address, amount: int) -> None:
    if amount <= 0:
        return
    _Payee(recipient).emit_transfer(value=u256(amount))


class DepositGate(gl.Contract):
    operator: Address
    tribunal: Address
    escrows: TreeMap[str, str]
    deposits_funded: u256
    deposits_released: u256

    def __init__(self, tribunal_address: str):
        self.operator = gl.message.sender_address
        tribunal = Address(str(tribunal_address).strip())
        if tribunal.as_hex.lower() == "0x" + "0" * 40:
            raise gl.vm.UserError("nonzero tribunal address required")
        self.tribunal = tribunal
        self.deposits_funded = u256(0)
        self.deposits_released = u256(0)

    # -- internal helpers ---------------------------------------------------
    def _operator(self) -> str:
        return self.operator.as_hex.lower()

    def _tribunal_case(self, case_id: str) -> dict:
        api = TribunalAPI(self.tribunal).view()
        if api.get_protocol_version() != TRIBUNAL_PROTOCOL:
            raise gl.vm.UserError("incompatible tribunal")
        raw = api.get_case(case_id)
        if not raw:
            raise gl.vm.UserError("unknown case on tribunal")
        case = json.loads(raw)
        if case.get("case_id") != case_id:
            raise gl.vm.UserError("tribunal case mismatch")
        return case

    def _tribunal_verdict(self, case_id: str, case: dict) -> dict:
        api = TribunalAPI(self.tribunal).view()
        raw = api.get_verdict(case_id)
        if not raw:
            raise gl.vm.UserError("no verdict recorded for this case")
        verdict = json.loads(raw)
        if verdict.get("case_id") != case_id:
            raise gl.vm.UserError("tribunal verdict mismatch")
        derived = _digest({
            "case_id": case_id,
            "snapshot_sha256": case["snapshot_sha256"],
            "landlord_evidence_sha256": case["landlord_evidence_sha256"],
            "tenant_evidence_sha256": case["tenant_evidence_sha256"],
            "items": [
                {"amount_wei": int(i["amount_wei"]), "outcome": i["outcome"],
                 "quote": i["quote"], "clause": i["clause"]}
                for i in verdict["items"]
            ],
            "total_deduction_wei": int(verdict["total_deduction_wei"]),
        })
        if derived != verdict.get("verdict_digest"):
            raise gl.vm.UserError("verdict digest does not re-derive from tribunal records")
        return verdict

    def _escrow(self, case_id: str) -> dict:
        raw = self.escrows.get(case_id, "")
        if not raw:
            raise gl.vm.UserError("no funded escrow for this case")
        return json.loads(raw)

    def _save_escrow(self, escrow: dict) -> None:
        paid = int(escrow["tenant_paid"]) + int(escrow["landlord_paid"])
        if paid + int(escrow["held"]) != int(escrow["deposit_wei"]):
            raise gl.vm.UserError("deposit conservation violated")
        if int(escrow["held"]) < 0 or int(escrow["tenant_paid"]) < 0 or int(escrow["landlord_paid"]) < 0:
            raise gl.vm.UserError("deposit underflow")
        self.escrows[escrow["case_id"]] = json.dumps(escrow, sort_keys=True)

    # -- funding ---------------------------------------------------------------
    @gl.public.write.payable
    def fund_deposit(self, case_id: str) -> None:
        case_id = str(case_id).strip()
        case = self._tribunal_case(case_id)
        if _sender() != case["landlord"]:
            raise gl.vm.UserError("only the landlord may fund the deposit")
        if case_id in self.escrows:
            raise gl.vm.UserError("deposit already funded")
        amount = int(gl.message.value)
        if amount != int(case["deposit_wei"]):
            raise gl.vm.UserError("fund amount must equal the case deposit exactly")
        self._save_escrow({
            "case_id": case_id,
            "landlord": case["landlord"],
            "tenant": case["tenant"],
            "deposit_wei": amount,
            "held": amount,
            "tenant_paid": 0,
            "landlord_paid": 0,
            "status": "FUNDED",
            "verdict_digest": "",
            "funded_at": _now(),
            "released_at": 0,
        })
        self.deposits_funded = u256(int(self.deposits_funded) + 1)

    # -- release -----------------------------------------------------------------
    @gl.public.write
    def release(self, case_id: str, verdict_digest: str) -> None:
        case_id = str(case_id).strip()
        escrow = self._escrow(case_id)
        if escrow["status"] != "FUNDED":
            raise gl.vm.UserError("deposit already released")
        if _sender() not in (escrow["landlord"], escrow["tenant"], self._operator()):
            raise gl.vm.UserError("only the landlord, tenant or operator may release")
        case = self._tribunal_case(case_id)
        if case["landlord"] != escrow["landlord"] or case["tenant"] != escrow["tenant"]:
            raise gl.vm.UserError("escrow parties do not match tribunal case")
        verdict = self._tribunal_verdict(case_id, case)
        if str(verdict_digest).strip() != verdict["verdict_digest"]:
            raise gl.vm.UserError("verdict digest mismatch: release must pin the verdict")
        deduction = int(verdict["total_deduction_wei"])
        refund = int(verdict["tenant_refund_wei"])
        if deduction < 0 or refund < 0 or deduction + refund != int(escrow["deposit_wei"]):
            raise gl.vm.UserError("verdict split does not conserve the deposit")
        # Zero-before-transfer: settle storage first, then move GEN.
        escrow["held"] = 0
        escrow["tenant_paid"] = refund
        escrow["landlord_paid"] = deduction
        escrow["status"] = "RELEASED"
        escrow["verdict_digest"] = verdict["verdict_digest"]
        escrow["released_at"] = _now()
        self._save_escrow(escrow)
        self.deposits_released = u256(int(self.deposits_released) + 1)
        _send_gen(Address(escrow["tenant"]), refund)
        _send_gen(Address(escrow["landlord"]), deduction)

    # -- views --------------------------------------------------------------------
    @gl.public.view
    def get_protocol_version(self) -> str:
        return PROTOCOL

    @gl.public.view
    def get_bindings(self) -> str:
        return json.dumps({
            "protocol": PROTOCOL,
            "tribunal": self.tribunal.as_hex.lower(),
            "operator": self._operator(),
        }, sort_keys=True)

    @gl.public.view
    def get_escrow(self, case_id: str) -> str:
        raw = self.escrows.get(str(case_id).strip(), "")
        if not raw:
            return ""
        escrow = json.loads(raw)
        escrow["conserved"] = (
            int(escrow["tenant_paid"]) + int(escrow["landlord_paid"]) + int(escrow["held"])
            == int(escrow["deposit_wei"])
        )
        return json.dumps(escrow, sort_keys=True)

    @gl.public.view
    def get_payouts(self, case_id: str) -> str:
        raw = self.escrows.get(str(case_id).strip(), "")
        if not raw:
            return ""
        escrow = json.loads(raw)
        return json.dumps({
            "case_id": escrow["case_id"],
            "status": escrow["status"],
            "deposit_wei": int(escrow["deposit_wei"]),
            "tenant_paid": int(escrow["tenant_paid"]),
            "landlord_paid": int(escrow["landlord_paid"]),
            "held": int(escrow["held"]),
            "conserved": (
                int(escrow["tenant_paid"]) + int(escrow["landlord_paid"]) + int(escrow["held"])
                == int(escrow["deposit_wei"])
            ),
        }, sort_keys=True)

    @gl.public.view
    def get_stats(self) -> str:
        return json.dumps({
            "protocol": PROTOCOL,
            "deposits_funded": int(self.deposits_funded),
            "deposits_released": int(self.deposits_released),
        }, sort_keys=True)
