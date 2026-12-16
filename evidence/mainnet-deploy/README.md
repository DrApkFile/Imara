# Imara mainnet deployment record (`gnoland-1`)

One line per mainnet transaction in `receipts.jsonl`, following
[the launch sheet](../../briefing/MAINNET_LAUNCH.md). Each transaction was
signed and broadcast by the team on their own machine; this folder records the
gnokey output they shared and the chain reads made afterwards.

| Step | What | Height | Gas used / wanted | Fee | Status after | Tx hash |
|---|---|---:|---|---:|---|---|
| 1 | Submit `gno.land/p/g1t8yrksdm32y64qltyfsccj4xxw53dm7elmvwdh/imara/mathx/v1` | 2325117 | 11,391,727 / 14,000,000 | 0.0175 GNOT | live (read 12:49 UTC); GPAS passed 11:48:13 UTC | `eiasWLx/IFdYEZuheKhaVnP+PRpHjx+2W1s36GuxPU8=` |
| 2 | Submit `gno.land/r/g1t8yrksdm32y64qltyfsccj4xxw53dm7elmvwdh/imara/oracle/v1` | 2325314 | 15,655,698 / 19,000,000 | 0.02375 GNOT | live (read 13:03 UTC); GPAS passed 12:01:07 UTC | `AGzh/OBivP/rThM0V7VR+N83nGw63GwJBk3QFsmEogU=` |
| 3 | Submit `gno.land/r/g1t8yrksdm32y64qltyfsccj4xxw53dm7elmvwdh/imara/v2` | 2326545 | 128,969,677 / 155,000,000 | 0.19375 GNOT | live (read 14:22 UTC); GPAS passed 13:21:37 UTC | `Qxtmw9qq0p7a+3vZLIKXZAuEIYD1doWriejBzPEd9Vg=` |
| 4 | Send 1.5 GNOT to attester 1 `g1nvjgkpzak2kuc732zehp9zs9jczc288q9lprur` | 2326616 | 1,238,235 / 1,500,000 | 0.001875 GNOT | attester holds 1.5 GNOT | `kG/XM87G68kxPy8dYAiuaHQzMZSp99m9Ix9NrIYFC8w=` |
| 5 | Send 1.5 GNOT to attester 2 `g1wtew5qxgqzt99qspldctzlk4y8mkmzv9dla677` | 2326620 | 1,238,235 / 1,500,000 | 0.001875 GNOT | attester holds 1.5 GNOT | `jSSey6Lm9Qa3k7MEZozNyZpjdnUxcgkl9vhLSKtEEKM=` |
| 6 | Send 1.5 GNOT to attester 3 `g16zdeexk6qhtc5vp9vuwh5sjyx6nlw8l7ckgal5` | 2326658 | 1,238,235 / 1,500,000 | 0.001875 GNOT | attester holds 1.5 GNOT | `kCT90PBaWbDM46XfLAK6TD4uerIFd09qdemtQA843Iw=` |

imara-dev balance after step 1: **99.9825 GNOT** (99982500 ugnot), and after
step 2: **99.95875 GNOT** (99958750 ugnot), both exactly the launch sheet's
expected figures. The 1.2831 GNOT storage deposit for mathx is
taken when it is enabled.

Gas used on mainnet is within 0.1% of the local v1.9.0 rehearsal (mathx
11,391,727 against 11,380,808; oracle 15,655,698 against 15,644,813), so the
caps hold as planned. The oracle's 1.1504 GNOT deposit is also taken at
enabling.

Both packages read `live` on `vm/qpkgmeta_json` (mathx at 12:49 UTC, the
oracle at 13:03 UTC). With both storage deposits taken, imara-dev holds
**97.52525 GNOT** (97525250 ugnot, read 13:04 UTC), exactly the launch
sheet's expected figure. The protocol (step 3) can now be submitted.

The protocol was submitted at height 2326545 (staged digest `63cff4fb…560ef`
matched; gas 128,969,677 against 128,958,8xx in the local rehearsal). imara-dev
then held **97.3315 GNOT** (97331500 ugnot), as expected. Its storage deposit
(about 12.718 GNOT, cap 16) is taken at enabling, 14:21:37 UTC.

Steps 4 to 6 funded the three mainnet attesters with 1.5 GNOT each (heights
2326616, 2326620 and 2326658). One earlier try for attester 3 stopped at a
wrong keyring password before signing, so nothing was sent or charged. Each
attester then held 1500000 ugnot and imara-dev **92.825875 GNOT**
(92825875 ugnot, read 13:31 UTC), as expected.

The protocol read `live` at 14:22 UTC. Its storage deposit was 12.7197 GNOT
(cap 16; 17 bytes more than the local rehearsal's 12.718), leaving imara-dev
**80.106175 GNOT** (80106175 ugnot). [The realm page](https://gno.land/r/g1t8yrksdm32y64qltyfsccj4xxw53dm7elmvwdh/imara/v2)
showed "Mainnet. Unaudited.", zero troves and "Frozen: price unavailable"
until the attesters' first prices, as planned.

Mainnet launch spend so far: 19.893825 GNOT of the 100 GNOT grant, of which
4.5 GNOT sits in the three attester accounts for oracle posts.

The first oracle prices landed at 18:29 UTC from [Actions run 49872237381](https://github.com/DrApkFile/Imara/actions/runs/49872237381).
[The oracle page](https://gno.land/r/g1t8yrksdm32y64qltyfsccj4xxw53dm7elmvwdh/imara/oracle/v1)
then read "Price (8 decimals): 4217209; fresh attesters: 3; available: true."
(GNOT at $0.0422), and the protocol page showed the same price with no
"Frozen" line. Attester 1 held 1494550 ugnot after its first post, so that
post cost 5,450 ugnot: the 3,750 ugnot fee plus a one-time storage deposit for
its first sample.

From 22:47 UTC on 2026-12-16 the mainnet Cloudflare trigger starts the attester workflow at :07, :27 and :47. Its first run (Actions run 49924547409) left all three attesters fresh at GNOT/USD 4034216 (8 decimals), read from the oracle render at 22:49 UTC.
