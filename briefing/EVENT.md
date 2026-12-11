# EVENT: Gnome Tavern (Gno.land, hosted on DoraHacks)

Researched: 2026-12-08
Sources: event rules as pasted by the user (copy in `briefing/RULES_SOURCE.txt`);
docs.gno.land/resources/gnoland-networks; docs.gno.land/builders/getting-started;
news coverage (wowtale.net 2026-11-24, coinfomania); public entrant repos on GitHub.
The DoraHacks page itself could not be fetched (client error), so the
pasted rules are the primary source.

## December 11 user update

The user confirms final judging is now on mainnet. Mainnet is the final-judging
target; the Onyx operational plan is early testing through December 16 at 13:00
UTC plus a reduced December 17–18 fallback. This task does not authorize or claim
a mainnet deployment. The original December 8 research below is retained as
historical context; this update supersedes its final-judging network assumption.

## At a glance
| Item | Detail |
|---|---|
| Build window | 2026-11-23 01:00 UTC → **2026-12-18 01:00 UTC** |
| Deadline in Lagos (WAT, UTC+1) | **Thu 2026-12-18 02:00** |
| Time left at research time | about 9 days (from Tue 2026-12-08 00:54 WAT) |
| Judging | Dec 18–21; winners announced Dec 21 |
| KYC deadline | Dec 22 (late KYC delays payout; 30 days to claim or forfeit) |
| Payout | Dec 23–24, in GNOT (or USDC where compliance requires) |
| Upfront prizes | 1st $2,000 · 2nd $1,000 · 14 × Builder Award $500 (16 winners, one prize per project) |
| Retention pool | up to $30,000: up to 1× upfront at month 3, up to 2× at month 6 (so up to 4× total) |
| Field size | unknown; ≥ 20 public entrant repos found on 2026-12-08, several teams entering 2–3 projects |

Discrepancy to note: news from 2026-11-24 and at least one entrant README say a
$20,000 pool; the pasted rules say $40,000 ($10k + $30k retention). The pasted
rules are internally consistent (2,000·3 + 1,000·3 + 14·500·3 = 30,000), so the
pool was probably raised. Does not change what we build.

## Scoring (upfront prizes)
| Criterion | Weight | Full marks looks like | Our planned proof |
|---|---|---|---|
| Technical quality | **40%** | Correct, clear code that works as described **in the deployment** | Tests in repo + the live realm behaves as README says |
| User appeal | 20% | People would want to use or share it; polished experience | 60-second judge path on gnoweb / web UI |
| Creativity | 20% | Original idea or fresh take on Gno.land | Something that uses what only Gno has |
| Docs and demo | 20% | Clear README; demo clearly shows the product | README verified from a clean clone; short demo video |

Heaviest item: technical quality, judged against the *live deployment*.
Judges are Gno.land team members reviewing in their own areas of expertise, so
idiomatic Gno (crossing functions, Render, p/ vs r/ split, avl trees, tests) matters.

Fatal gates: no working testnet deployment, no public repo, or no real Gno
component → disqualified. Name with a "Gno" prefix or official-looking
branding → may be disqualified.

## Eligibility gates (acceptance IDs)
| ID | Requirement | How we verify | Evidence |
|---|---|---|---|
| A01 | Live, working deployment on the current testnet (Onyx, `onyx-1`) with the link | script calls every public function on the live realm | `evidence/A01-live-deploy.md` |
| A02 | Public code repository | clean clone in CI | repo URL |
| A03 | Genuine Gno component (realm or package) | `gno test` passes; realm on chain | test log |
| A04 | README: what it does + how to use | follow it from a clean clone | audit checklist |
| A05 | Demo video showing it working | recorded against the live realm | video link |
| A06 | Short description | DoraHacks field | `SUBMISSION.md` |
| A07 | Name has no "Gno" prefix and no official-looking branding | manual check of name, paths, UI | — |
| A08 | Own work; third-party code licensed and credited | license check | README credits |
| A09 | Still deployed and working at the moment of submission | re-run A01 script on submit day | `evidence/A09-submit-day.md` |

## Builder Retention Prize (months 3 and 6 after Dec 21)
Judged on **mainnet** (`gnoland-1`), not testnet. Targets:
| ID | Criterion | Month 3 | Month 6 |
|---|---|---|---|
| R01 | Realm still live on mainnet | yes | yes |
| R02 | ≥ 1 release or mainnet deploy per month | yes | yes |
| R03 | Checkpoint form: link, demo, usage numbers | yes | yes |
| R04 | Unique addresses | 50 | 100 |
| R05 | Transactions **directly** calling our realms (cross-realm calls don't count) | 500 | 1,500 |
| R06 | Monthly active addresses | 20 | 50 |
| R07 | At least one other project imports or uses it | yes | yes |
| R08 | Followers/members across X, Telegram, Discord | 200 | 500 |
| R09 | ≥ 2 public project updates per month | yes | yes |

Team-funded wallets don't count. Not guaranteed. This pool is 3× the upfront
pool, so the idea should have a plausible path to real mainnet users and to
being imported by another project.

## Entry type chosen and why
No tracks. Types offered: dApp, realm, tool, demo. Decided in `IDEA_CHECK.md`.

## Stack, hosting and "real work" rules
- Current testnet: **Onyx / Test17**, chain ID `onyx-1`, RPC
  `https://rpc.onyx.testnets.gno.land:443` (alias `rpc.latest.testnets.gno.land`).
  Faucet at faucet.gno.land. Pearl (`pearl-1`) is retired.
- Mainnet `gnoland-1` launched 2026-09-12; no faucet; RPC `https://rpc.gno.land:443`.
- Deploy under our own address namespace `gno.land/r/<g1addr>/<name>`; no registration needed.
- **Onyx appears to review new packages before enabling them** (one entrant reports
  "inert mode": deployed packages queue for automated GPAS review and are enabled
  if they pass; docs point at `gpas.latest.testnets.gno.land` to see refusals).
  Unverified: confirm with a reality spike. Implication: deploy early, not on the last day.
- Package paths are immutable: a fix means a new path (`.../v2`). Plan versioned paths.
- Testnet may be reset at any time (disclosure). Keep a redeploy script.

## What judges read, in order (best guess)
DoraHacks BUIDL page (short description, video) → deployment link (gnoweb) →
repo README → code. Make the first 60 seconds work from the gnoweb link alone.

## Submission fields → where our answer lives
| Field | Source |
|---|---|
| Deployment link | `README.md` top + `SUBMISSION.md` |
| Repo | GitHub |
| Demo video | `SUBMISSION.md` |
| Short description | `SUBMISSION.md` |

## Rules on commits, history, prior work, updates
- Prior work is allowed if it meets the requirements; one upfront prize per project;
  a team may submit several distinct projects.
- Nothing said about commits during judging. Safe choice: freeze the submitted
  deployment and tag the repo at submission; any later work goes to a new tag.
- Original work only; mass-generated entries disqualified. Commit as we go.

## Past winners and calibration
First Gnome Tavern edition found; no past winners. Calibrate against current
entrants (see `LANDSCAPE.md`).

## Open questions for organisers (Discord #gnome-tavern-hackathon)
1. Is the Onyx package review (GPAS) expected to delay enabling new realms? How long?
2. May we keep committing to the repo during judging (Dec 18–21)?
3. For retention: is the realm expected at the same mainnet path, or may it move to `v2`?
