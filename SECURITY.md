# DEPOSITDESK security review

Scope: `contracts/DepositTribunal.py` and `contracts/DepositGate.py` on GenLayer Studionet (testnet). Not audited. Each check below maps to the mechanism in code and the unit test that proves it (`python3 -m unittest discover -s tests -v`, 43 tests). Live negative transactions on Studionet are recorded in `tests/studionet-demo-transcript.txt` and `docs/E2E_EVIDENCE.md`.

| # | Check | Mechanism | Test |
|---|---|---|---|
| 1 | Double-release (replay payout) | Escrow status flips to RELEASED and `held` is zeroed in storage before any transfer; a second `release` reverts on status | `test_double_release_reverts` |
| 2 | Zero-before-transfer ordering | `release` writes settled escrow state (held=0, payouts recorded) via `_save_escrow` before `_send_gen` calls | `test_release_splits_exactly_and_conserves` |
| 3 | Stale / wrong verdict digest | Gate compares the supplied digest to the tribunal verdict and re-derives it from public case + verdict records | `test_release_wrong_digest_reverts`, `test_verdict_digest_rederives_from_public_records` |
| 4 | Cross-case digest reuse | Digest pins `case_id`, snapshot hash and both evidence hashes; another case's digest cannot match | `test_release_with_other_case_digest_reverts` |
| 5 | Tampered verdict record | Gate re-derivation fails if any verdict field (items, total) is altered after recording | `test_gate_rejects_tampered_verdict_digest` |
| 6 | Release before verdict | Gate requires a tribunal verdict; `get_verdict` empty reverts before any state change | `test_release_before_verdict_reverts` |
| 7 | Wrong-role release | Only landlord, tenant or operator may release; unrelated senders revert | `test_release_by_stranger_reverts`, `test_release_by_operator_works` |
| 8 | Wrong fund amount | Payable `fund_deposit` requires `msg.value == case deposit` exactly | `test_fund_wrong_amount_reverts` |
| 9 | Double funding | Existing escrow (FUNDED or RELEASED) rejects further funding | `test_fund_twice_reverts` |
| 10 | Funding by non-landlord / unknown case | Sender must equal the tribunal case landlord; unknown cases revert | `test_fund_by_non_landlord_reverts`, `test_fund_unknown_case_reverts` |
| 11 | Release of unfunded case | Escrow must exist and be FUNDED | `test_release_unfunded_case_reverts` |
| 12 | Conservation on every write | `_save_escrow` asserts `tenant_paid + landlord_paid + held == deposit` and non-negativity before persisting | `test_fund_exact_amount_creates_conserved_escrow`, `test_conservation_across_two_cases` |
| 13 | Verdict split conservation | Gate re-checks `refund + deduction == deposit` from tribunal fields before paying | `test_release_splits_exactly_and_conserves`, `test_release_full_refund_pays_tenant_only` |
| 14 | Validator disagreement | `run_nondet_unsafe` requires validators to agree on (amount, outcome) pairs + total; disagreement raises and records no verdict | `test_validator_disagreement_records_no_verdict` |
| 15 | Ungrounded quote | Leader rejects any item whose quote is not a verbatim substring of the evidence record | `test_ungrounded_quote_rejected` |
| 16 | Ungrounded clause | Leader rejects any item whose clause is not a verbatim substring of the lease rubric | `test_ungrounded_clause_rejected` |
| 17 | Invented amount | Item amount must appear verbatim in the landlord evidence brief | `test_amount_not_in_landlord_evidence_rejected` |
| 18 | Deductions exceeding deposit | Leader rejects totals above the deposit; gate independently re-checks the split | `test_justified_total_exceeding_deposit_rejected` |
| 19 | Prompt injection via evidence | Briefs are wrapped in UNTRUSTED delimiters, delimiter-bearing briefs are rejected at submission, and the prompt instructs judging only against the rubric | `test_prompt_injection_is_wrapped_and_judged_against_rubric`, `test_submit_evidence_delimiter_breakout_reverts` |
| 20 | Evidence tampering after verdict | `submit_evidence` requires status OPEN; evidence hashes are pinned into the verdict digest | `test_submit_evidence_after_verdict_reverts` |
| 21 | Evidence submitted by wrong side | Sender must be the named party or the operator acting on their behalf | `test_submit_evidence_wrong_side_sender_reverts`, `test_submit_evidence_by_operator_on_behalf_works` |
| 22 | Case opening abuse | Only a party or operator may open; landlord ≠ tenant; deposit bounds; unique case id; text size bounds | `test_open_case_by_stranger_reverts`, `test_open_case_landlord_equals_tenant_reverts`, `test_open_case_zero_deposit_reverts`, `test_open_duplicate_case_id_reverts`, `test_open_case_oversized_rubric_reverts` |
| 23 | Double adjudication | `adjudicate` requires status OPEN and operator sender; both evidences required | `test_adjudicate_twice_reverts`, `test_adjudicate_by_non_operator_reverts`, `test_adjudicate_missing_evidence_reverts` |
| 24 | Secrets handling | Deploy script reads the key from a 0600 file outside the repo, asserts the wallet address before signing, and never logs the key; repo contains no keys or tokens | manual review of `scripts/deploy_and_demo.py` |

Known limits: testnet only, not audited; evidence briefs are public summaries and the contracts do not fetch off-chain documents; the demo tenant never signs (operator submits tenant evidence on their behalf; refunds are passive receipts). Zero-amount transfers are skipped, so a full-refund verdict pays only the tenant.
