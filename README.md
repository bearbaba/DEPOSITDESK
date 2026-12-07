# DEPOSITDESK — Consensus Rental-Deposit Adjudication with One-Time Release Gate

Rental-deposit disputes are subjective: was that wall damage, or normal wear? Does a cleaning deduction have evidence behind it? DEPOSITDESK settles those questions with evidence instead of signatures. A landlord and tenant seal the lease deduction rubric and the move-in handover brief on-chain, each side submits an evidence brief, and GenLayer validators judge every claimed deduction item against the rubric — grounding each verdict in a verbatim quote from the evidence record and a verbatim clause from the rubric. The verdict alone moves nothing: a separate gate contract holds the deposit in test GEN and releases it exactly once against the verdict digest, splitting the refund deterministically.

![DEPOSITDESK logo](depositdesk-logo.png)

## Live on Studionet

- DepositTribunal: `0x61c56e72587512141b23068c638b76A249929369` — https://explorer-studio.genlayer.com/address/0x61c56e72587512141b23068c638b76A249929369
- DepositGate: `0x461C366A47e84a9625D5360b44783db6b0718fCc` — https://explorer-studio.genlayer.com/address/0x461C366A47e84a9625D5360b44783db6b0718fCc
- Web app: https://bearbaba.github.io/DEPOSITDESK/ — a product workspace with five screens: Overview (guided workflow + pinned contracts with a live read check), New deposit case (interactive builder that previews the on-chain snapshot hash, generates the exact contract-call payloads and a downloadable case JSON, and looks up live cases by ID), Evidence & verdicts (filing view + per-item verdicts with verbatim quotes and clauses), Release (escrow split, conservation check, rejected abuse attempts), and Audit trail (all 21 transactions, filterable). Case/verdict/escrow state is read live from the contracts via `gen_call` when the Studionet RPC answers; otherwise the bundled demo snapshot (`docs/data.json`) is shown and labelled. The page never signs or sends transactions — writes happen in GenLayer Studio.
- Full transaction table: [docs/E2E_EVIDENCE.md](docs/E2E_EVIDENCE.md)
- Raw demo transcript: [tests/studionet-demo-transcript.txt](tests/studionet-demo-transcript.txt)

Demo summary: Case A (wall repaint with invoice + unsupported cleaning claim) settled with a partial justified deduction; Case B (pre-existing carpet stain documented at move-in) refunded in full. Five abuse attempts — release before verdict, wrong-amount funding, wrong verdict digest, release by an unrelated account, and double-release replay — were rejected on-chain with the escrow untouched.

## Why this needs GenLayer

Whether damage goes beyond normal wear, and whether evidence supports a deduction, are subjective questions no deterministic contract can answer. DEPOSITDESK splits the work: validators independently re-derive the per-item verdicts and must agree on the decision-bearing fields (each item's amount and outcome, and the total justified deduction), while every money movement stays deterministic — the gate re-derives the verdict digest from public tribunal records, checks the split conserves the deposit exactly, zeroes the escrow in storage, and only then transfers.

## How it works

1. **Open case.** `open_case` seals the lease rubric and handover brief with an on-chain snapshot hash and records landlord, tenant and deposit amount.
2. **Fund.** The landlord calls payable `fund_deposit` with exactly the case deposit; the gate holds it under the conservation invariant `tenant_paid + landlord_paid + held = deposit`, asserted on every write.
3. **Evidence.** Each side submits one brief (deduction claims with invoice/photo references; rebuttals). Briefs are untrusted data: wrapped in explicit delimiters in the judging prompt, and briefs containing those delimiters are rejected.
4. **Adjudicate.** Validators judge each claimed item JUSTIFIED or UNJUSTIFIED. Amounts must appear verbatim in the landlord evidence, quotes verbatim in the evidence record, clauses verbatim in the rubric. The verdict digest pins case + snapshot + both evidence hashes + items + total.
5. **Release once.** `release(case_id, verdict_digest)` re-derives the digest, settles storage before transferring, and pays tenant (deposit − justified deductions) and landlord (justified deductions). A second release reverts.

## Interface

### DepositTribunal

| Method | Kind | Purpose |
|---|---|---|
| `open_case` | write | Seal rubric + handover brief; record parties and deposit |
| `submit_evidence` | write | Submit one side's evidence brief (sealed after verdict) |
| `adjudicate` | write | Validator consensus per deduction item; records verdict + digest |
| `get_case` | view | Public case record incl. briefs and hashes |
| `get_verdict` | view | Per-item verdicts, totals, verdict digest |
| `get_stats` / `get_protocol_version` | view | Counters and protocol id |

### DepositGate

| Method | Kind | Purpose |
|---|---|---|
| `fund_deposit` | payable write | Landlord funds the exact case deposit |
| `release` | write | One-time split against the verdict digest |
| `get_escrow` / `get_payouts` | view | Escrow state, payouts, conservation flag |
| `get_bindings` / `get_stats` / `get_protocol_version` | view | Tribunal binding and counters |

## Security notes

See [SECURITY.md](SECURITY.md) for the full checklist mapped to test names: double-release, stale/cross-case digest, wrong role, release-before-verdict, wrong fund amount, validator disagreement, ungrounded quote/clause/amount, prompt injection, and conservation across cases. The gate never trusts a supplied digest: it re-derives it from the tribunal's public records before paying.

## Testing

```bash
python3 -m unittest discover -s tests -v
```

43 tests pass locally (off-chain GenVM stub). `genvm-lint check` passes for both contracts (DepositTribunal 7 methods, DepositGate 7 methods). Real consensus behaviour is verified on Studionet; see the transcript.

## Deploy and demo

```bash
python3 scripts/deploy_and_demo.py
```

Deploys both contracts to Studionet and runs the full two-case demo with negative-path transactions. The deploy key is read from a 0600 file outside the repo and the wallet address is asserted before signing.

## Limits

Testnet demonstration only; not audited. The demo signs with the operator/landlord wallet and a second demo wallet for the wrong-role attempt; the tenant of record never signs (tenant evidence is submitted by the operator on the tenant's behalf, and the tenant refund is a passive receipt verified by balance delta). Evidence briefs are public on-chain summaries; the contracts do not fetch off-chain documents. No real tenancy, property, or money is involved.
