# Imara tokenomics research

Source for the whitepaper served at `/whitepaper` (`web/public/whitepaper/`).

- `WHITEPAPER.md`: the paper (source of truth).
- `data/`: GNOT price data from Kraken's public OHLC API, with `SOURCES.md`.
- `sim/stress.py`: stress tests that replay real GNOT prices against the mainnet parameters
  (`gno/r/imara/mainnet/params.gno`). Seeded and repeatable; writes `sim/results.json`.
- `sim/charts.py`: builds the SVG charts in `charts/` from the data and results.
- `template.html`: page layout for the HTML build.

Rebuild:

```sh
python3 research/tokenomics/sim/stress.py
python3 research/tokenomics/sim/charts.py
cp research/tokenomics/charts/*.svg web/public/whitepaper/charts/
sed 's#](charts/#](/whitepaper/charts/#g' research/tokenomics/WHITEPAPER.md > /tmp/wp.md
pandoc /tmp/wp.md -t html5 --standalone --template research/tokenomics/template.html \
  --toc --toc-depth=2 -o web/public/whitepaper/index.html
```
