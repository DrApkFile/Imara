# Toolchain

Recorded 2026-12-08T08:25:43.973021+00:00. Installed from the current [official installation guide](https://docs.gno.land/builders/install/).

| Tool | Verified version | Verification |
|---|---|---|
| gno | v1.8.1 | `~/.gno/bin/gno version` |
| gnokey | v1.8.1 | `~/.gno/bin/gnokey version` |
| gnodev | v1.8.1 release binary | `~/.gno/bin/gnodev --help`; `go version -m ~/.gno/bin/gnodev` reports release ldflags and revision `296f29ac3a70e2110bdc84c0975aa43625b31132` |
| Go (host) | go1.27.2-X:nodwarf5 linux/amd64 | `go version` |

Binaries: `~/.gno/bin`. Matching standard library and examples: `~/.gno/src`, tag `v1.8.1`, commit `296f29ac3a70e2110bdc84c0975aa43625b31132`.

For each shell:

```sh
source ~/.gno/env.sh
```

This sets PATH and GNOROOT; shell startup files were not modified.

## Testnet key

- Name: `imara-dev`; Onyx testnet use only. Never use this key on mainnet.
- Address: `g1t8yrksdm32y64qltyfsccj4xxw53dm7elmvwdh`.
- Keybase: `~/.config/gno` (gnokey default).
- Random encryption passphrase: `~/.config/imara-onyx/imara-dev.passphrase` (mode 0600, outside the repository).
- Mnemonic printing suppressed with `-nobackup`. No private key, mnemonic or passphrase is included in evidence.
- Funded on 2026-12-08: balance query confirmed `300000000ugnot` on Onyx (`onyx-1`); raw evidence `L0-funded.log`.
- Ran `bash scripts/set-address.sh g1t8yrksdm32y64qltyfsccj4xxw53dm7elmvwdh`; math tests passed (8). Full pre-commit suite passed (11).

## Installation surprises

The unpinned installer hit GitHub's anonymous API rate limit. Pinning `v1.8.1`, the highest final v1 release found via `git ls-remote`, succeeded and verified SHA-256 checksums. The precompiled binaries refer to a build-machine source directory; the matching source checkout and GNOROOT are needed locally. `gnodev version` is not a version command: it tried to start a local node with `version` as a directory and failed on missing standard libraries before the source checkout. That failed output is preserved with its generated local-dev fixture mnemonic redacted. Use `--help` and build metadata to verify gnodev.

## Workspace and remote dependency resolution

The repository needs an empty root `gnowork.toml`. Local test paths must start with `./`: `gno test ./gno/p/imara/mathx` passes, while the unprefixed form is resolved as a standard-library import. Fetch Onyx-only dependencies explicitly before testing:

```sh
gno mod download -remote-overrides gno.land=https://rpc.onyx.testnets.gno.land:443
gno test ./gno/...
```

The default downloader queried mainnet and could not find Clarion. The explicit Onyx download succeeded. Concurrent cold-cache test processes also produced `modcache already locked`; downloads were completed before retrying. Use `python3 scripts/spike-command.py <unique-label> <command...>` to preserve raw output and timestamps. `--sign` supplies the private passphrase through stdin and sets `IMARA_SPIKE_PASSWORD_STDIN=1` for the deploy script. No passphrase is recorded.
