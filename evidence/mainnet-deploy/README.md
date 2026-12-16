# Imara mainnet deployment record (`gnoland-1`)

One line per mainnet transaction in `receipts.jsonl`, following
[the launch sheet](../../briefing/MAINNET_LAUNCH.md). Each transaction was
signed and broadcast by the team on their own machine; this folder records the
gnokey output they shared and the chain reads made afterwards.

| Step | What | Height | Gas used / wanted | Fee | Status after | Tx hash |
|---|---|---:|---|---:|---|---|
| 1 | Submit `gno.land/p/g1t8yrksdm32y64qltyfsccj4xxw53dm7elmvwdh/imara/mathx/v1` | 2325117 | 11,391,727 / 14,000,000 | 0.0175 GNOT | live (read 12:49 UTC); GPAS passed 11:48:13 UTC | `eiasWLx/IFdYEZuheKhaVnP+PRpHjx+2W1s36GuxPU8=` |
| 2 | Submit `gno.land/r/g1t8yrksdm32y64qltyfsccj4xxw53dm7elmvwdh/imara/oracle/v1` | 2325314 | 15,655,698 / 19,000,000 | 0.02375 GNOT | live (read 13:03 UTC); GPAS passed 12:01:07 UTC | `AGzh/OBivP/rThM0V7VR+N83nGw63GwJBk3QFsmEogU=` |
| 3 | Submit `gno.land/r/g1t8yrksdm32y64qltyfsccj4xxw53dm7elmvwdh/imara/v2` | 2326545 | 128,969,677 / 155,000,000 | 0.19375 GNOT | inert; GPAS passed 13:21:37 UTC, enabling at 14:21:37 UTC | `Qxtmw9qq0p7a+3vZLIKXZAuEIYD1doWriejBzPEd9Vg=` |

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
