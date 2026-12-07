# DEPOSITDESK — End-to-end evidence (Studionet)

- DepositTribunal: `0x61c56e72587512141b23068c638b76A249929369` — https://explorer-studio.genlayer.com/address/0x61c56e72587512141b23068c638b76A249929369
- DepositGate: `0x461C366A47e84a9625D5360b44783db6b0718fCc` — https://explorer-studio.genlayer.com/address/0x461C366A47e84a9625D5360b44783db6b0718fCc
- Web app: https://bearbaba.github.io/DEPOSITDESK/
- Raw transcript: `tests/studionet-demo-transcript.txt`

Every transaction below is FINALIZED on GenLayer Studionet. Expected rejections finalized with execution ERROR and were proven by state readbacks in the transcript (escrow unchanged, no payout recorded).

## Transaction set

| Step | Result | Tx |
|---|---|---|
| deploy tribunal | None 1 | [0x6c77212f4dee1dcebe7aab8ffe335ac3565490b599e58f9920b817ff408088fd](https://explorer-studio.genlayer.com/tx/0x6c77212f4dee1dcebe7aab8ffe335ac3565490b599e58f9920b817ff408088fd) |
| deploy gate | None 1 | [0x301a1ef5782fef17c462af4819417428e6a68989b84dfe8306d8cc8f2bc6ec1d](https://explorer-studio.genlayer.com/tx/0x301a1ef5782fef17c462af4819417428e6a68989b84dfe8306d8cc8f2bc6ec1d) |
| open case A | None 1 | [0xd37382db482ccd9bca8646501fa656d783507886ffe65884ff4772236cc2dc41](https://explorer-studio.genlayer.com/tx/0xd37382db482ccd9bca8646501fa656d783507886ffe65884ff4772236cc2dc41) |
| fund case A deposit | None 1 | [0x7d9fccca6c5907e0106a8b16ba48e59b084cfafd17d8e6c9f76a564456f7bb4c](https://explorer-studio.genlayer.com/tx/0x7d9fccca6c5907e0106a8b16ba48e59b084cfafd17d8e6c9f76a564456f7bb4c) |
| landlord evidence A | None 1 | [0xd3e3af55788a58d6b94c53dc1f7e070e53e9da32077b39663c9d583f538394cc](https://explorer-studio.genlayer.com/tx/0xd3e3af55788a58d6b94c53dc1f7e070e53e9da32077b39663c9d583f538394cc) |
| tenant evidence A (operator on behalf) | None 1 | [0xa07aa2ff9abe771382ab9b71f029f25556d62f95b00758167474a21265fbdae5](https://explorer-studio.genlayer.com/tx/0xa07aa2ff9abe771382ab9b71f029f25556d62f95b00758167474a21265fbdae5) |
| release A before verdict (expect rejection) | None 1 | [0x42b8e945f002f979711fca103fc2f9aead80448e2423f8b550e6aebe6d30cd18](https://explorer-studio.genlayer.com/tx/0x42b8e945f002f979711fca103fc2f9aead80448e2423f8b550e6aebe6d30cd18) |
| adjudicate depositdesk-a attempt 1 | None 1 | [0xc89d11408a59529da7c4e0f7cb622d183210bfcd1781a4a820436069f25e7ca6](https://explorer-studio.genlayer.com/tx/0xc89d11408a59529da7c4e0f7cb622d183210bfcd1781a4a820436069f25e7ca6) |
| release A wrong digest (expect rejection) | None 1 | [0x14c84a2b11bcc650c56b5f782d3a5ccf244bb35178c0da8a49c26014f79a128b](https://explorer-studio.genlayer.com/tx/0x14c84a2b11bcc650c56b5f782d3a5ccf244bb35178c0da8a49c26014f79a128b) |
| release A by stranger (expect rejection) | None 1 | [0xa5a3f4c65ae559822e529ca221d159730234e93ad066cb928e4a8b639deabbb3](https://explorer-studio.genlayer.com/tx/0xa5a3f4c65ae559822e529ca221d159730234e93ad066cb928e4a8b639deabbb3) |
| release A wrong digest (expect rejection) | None 1 | [0xff73262be18de37b3f60fc15dac5a5e507ae376bd160ebbfb2b06cea59329e12](https://explorer-studio.genlayer.com/tx/0xff73262be18de37b3f60fc15dac5a5e507ae376bd160ebbfb2b06cea59329e12) |
| release A by stranger (expect rejection) | None 1 | [0x67465b2b4aa8485590229050ca9bc579eee9c5a7880a0330c45461c431564778](https://explorer-studio.genlayer.com/tx/0x67465b2b4aa8485590229050ca9bc579eee9c5a7880a0330c45461c431564778) |
| release A | None 1 | [0xf62f5ff1b68457f539a6c238c04167032da16081c5188bf1ca824f2a76ba017d](https://explorer-studio.genlayer.com/tx/0xf62f5ff1b68457f539a6c238c04167032da16081c5188bf1ca824f2a76ba017d) |
| release A replay (expect rejection) | None 1 | [0x6abd6ff4f1d449a6c9f0349cacad1d587bb6ded64068f4e735202ed2e262770b](https://explorer-studio.genlayer.com/tx/0x6abd6ff4f1d449a6c9f0349cacad1d587bb6ded64068f4e735202ed2e262770b) |
| open case B | None 1 | [0x58066230de3e18cbea0fca0e9d55db644c2841c94a1700ac60e1ed2851ca5ed2](https://explorer-studio.genlayer.com/tx/0x58066230de3e18cbea0fca0e9d55db644c2841c94a1700ac60e1ed2851ca5ed2) |
| fund case B wrong amount (expect rejection) | None 1 | [0x207b82793f834cd6cd46627b76468dbf1a28a8ef1b5caa813c8886408233bcd4](https://explorer-studio.genlayer.com/tx/0x207b82793f834cd6cd46627b76468dbf1a28a8ef1b5caa813c8886408233bcd4) |
| fund case B deposit | None 1 | [0x0b2ecbf123b0162c280b3ffed6b839d0e64c277f2519282e0c722c4dcf6a8956](https://explorer-studio.genlayer.com/tx/0x0b2ecbf123b0162c280b3ffed6b839d0e64c277f2519282e0c722c4dcf6a8956) |
| landlord evidence B | None 1 | [0xbc52ecd6e1bd9a154a5617b5c4ac54cbd36bf463eebdfc6bedaffce94fd3f3a1](https://explorer-studio.genlayer.com/tx/0xbc52ecd6e1bd9a154a5617b5c4ac54cbd36bf463eebdfc6bedaffce94fd3f3a1) |
| tenant evidence B (operator on behalf) | None 1 | [0xefd0c80edad14d75038aeb72623b19ab159c3baa5677986e7eda1bda1ce892ed](https://explorer-studio.genlayer.com/tx/0xefd0c80edad14d75038aeb72623b19ab159c3baa5677986e7eda1bda1ce892ed) |
| adjudicate depositdesk-b attempt 1 | None 1 | [0xd2379cc290c0d3aade22471b3ba5e37d2f2c3fdbd03e526f3da8ee3fe533ad46](https://explorer-studio.genlayer.com/tx/0xd2379cc290c0d3aade22471b3ba5e37d2f2c3fdbd03e526f3da8ee3fe533ad46) |
| release B full refund | None 1 | [0x426f18b31fe0df02c856c95fc3abffc352e30cface28783e078719d7726ab641](https://explorer-studio.genlayer.com/tx/0x426f18b31fe0df02c856c95fc3abffc352e30cface28783e078719d7726ab641) |

## Final state (read back from contracts)

### depositdesk-a

- Deposit: 50000000000000000 wei; status: VERDICT
- Item "repaint living-room wall": 20000000000000000 wei — JUSTIFIED (quote: "Move-out photo set P-114 shows black scuff marks across the living-room wall; painter invoice INV-778 total 20000000000000000 wei."; clause: "Deposit deductions are justified only for damage beyond normal wear documented in the handover brief and supported by a repair invoice or dated photo evidence in the landlord evidence.")
- Item "deep cleaning": 15000000000000000 wei — UNJUSTIFIED (quote: "The unit needed deep cleaning at move-out."; clause: "Cleaning deductions require evidence that the unit was returned dirtier than the handover condition.")
- Total justified deduction: 20000000000000000 wei; tenant refund: 30000000000000000 wei
- Verdict digest: `8450f41dc781d18e64de2aa1ea6eb5e3a7c0e731c57e67a7f826a160b9b08389`
- Escrow: RELEASED, held 0, tenant_paid 30000000000000000, landlord_paid 20000000000000000, conserved True

### depositdesk-b

- Deposit: 30000000000000000 wei; status: OPEN
- Item "carpet stain removal": 10000000000000000 wei — UNJUSTIFIED (quote: "Bedroom carpet has a light stain near the door, recorded at move-in."; clause: "Cleaning deductions require evidence that the unit was returned dirtier than the handover condition.")
- Total justified deduction: 0 wei; tenant refund: 30000000000000000 wei
- Verdict digest: `d559cf9f63fe3df9766c33f166628ca4a643f230e6a350795be92af901e7785d`
- Escrow: RELEASED, held 0, tenant_paid 30000000000000000, landlord_paid 0, conserved True

## Verification

- 43/43 unit tests pass (`python3 -m unittest discover -s tests -v`).
- `genvm-lint check` clean for both contracts (7 methods each).
- Tenant balance deltas in the transcript equal the verdict refunds exactly (the tenant pays no fees in this demo).
- Studionet/testnet only; not audited.
