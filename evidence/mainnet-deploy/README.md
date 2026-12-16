# Imara mainnet deployment record (`gnoland-1`)

One line per mainnet transaction in `receipts.jsonl`, following
[the launch sheet](../../briefing/MAINNET_LAUNCH.md). Each transaction was
signed and broadcast by the team on their own machine; this folder records the
gnokey output they shared and the chain reads made afterwards.

| Step | What | Height | Gas used / wanted | Fee | Status after | Tx hash |
|---|---|---:|---|---:|---|---|
| 1 | Submit `gno.land/p/g1t8yrksdm32y64qltyfsccj4xxw53dm7elmvwdh/imara/mathx/v1` | 2325117 | 11,391,727 / 14,000,000 | 0.0175 GNOT | inert; GPAS passed 11:48:13 UTC, enabling at 12:48:13 UTC | `eiasWLx/IFdYEZuheKhaVnP+PRpHjx+2W1s36GuxPU8=` |

imara-dev balance after step 1: **99.9825 GNOT** (99982500 ugnot), exactly the
launch sheet's expected figure. The 1.2831 GNOT storage deposit for mathx is
taken when it is enabled.

Gas used on mainnet (11,391,727) is within 0.1% of the local v1.9.0
rehearsal (11,380,808), so the 14M gas cap holds as planned.
