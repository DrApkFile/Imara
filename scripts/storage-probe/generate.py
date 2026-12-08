#!/usr/bin/env python3
"""Reproduce the bundled-filetest initialization experiment.

The CLI pre-initializes imported realms, so an import-only filetest has no
initialization delta. A fresh filetest realm measures initialization itself.
This CLI version does not expose successful initialization deltas; use
estimate.go for the fresh-store SDK measurement. This never starts a node,
signs a transaction, or connects to Onyx.
"""
from pathlib import Path
import re

project = Path(__file__).resolve().parents[2]
source = project / "gno/r/imara/v1"
imports = set()
bodies = []
for path in sorted(source.glob("*.gno")):
    if path.name.endswith(("_test.gno", "_filetest.gno")):
        continue
    body = path.read_text()
    body = re.sub(r"(?m)^package imara\s*", "", body)
    for block in re.findall(r"(?ms)^import \((.*?)^\)", body):
        imports.update(line.strip() for line in block.splitlines() if line.strip())
    imports.update(re.findall(r'(?m)^import ("[^"\n]+")', body))
    body = re.sub(r"(?ms)^import \(.*?^\)\s*", "", body)
    body = re.sub(r'(?m)^import "[^"\n]+"\s*', "", body)
    bodies.append("// Source: " + path.name + "\n" + body)
module = re.search(r'module = "([^"]+)"', (source / "gnomod.toml").read_text())[1]
module = module.removesuffix("/v1") + "/v9"  # Unused local path of the same length.
result = "// PKGPATH: " + module + "\npackage imara\n\nimport (\n"
result += "\n".join("\t" + line for line in sorted(imports)) + "\n)\n\n"
result += "\n\n".join(bodies)
result += "\nfunc main() { if TotalSupply() != 0 { panic(ErrMath) } }\n"
target = Path(__file__).with_name("initialized_filetest.gno")
target.write_text(result)
print("Wrote " + str(target.relative_to(project)))
