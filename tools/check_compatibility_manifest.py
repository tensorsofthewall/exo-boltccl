#!/usr/bin/env python3
"""Check that compatibility.json agrees with pyproject.toml and the extension source.

The sources stay the single definition; this check fails when the manifest drifts from them. The minimum BoltCCL package is read from CMakeLists.txt and the C ABI version from the documented contract in exo_boltccl/__init__.py;
nothing is imported or built.
"""
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
manifest = json.loads((ROOT / "compatibility.json").read_text())
pyproject = (ROOT / "pyproject.toml").read_text()

cmake = (ROOT / "CMakeLists.txt").read_text()
minimum = re.search(r"find_package\(BoltCCL\s+([0-9.]+)\s+CONFIG", cmake).group(1)
abi = re.search(r"BoltCCL\s*\(C ABI (\d+)\)", (ROOT / "exo_boltccl" / "__init__.py").read_text())

checks = {
    "package.development_version": (manifest["package"]["development_version"], re.search(r'^version\s*=\s*"([^"]+)"', pyproject, re.M).group(1)),
    "python.requires": (manifest["python"]["requires"], re.search(r'requires-python\s*=\s*"([^"]+)"', pyproject).group(1)),
    "requires_boltccl.minimum_package": (manifest["requires_boltccl"]["minimum_package"], minimum),
    "requires_boltccl.c_abi": (tuple(manifest["requires_boltccl"]["c_abi"]), (int(abi.group(1)),) if abi else None),
}
bad = [k for k, (declared, actual) in checks.items() if declared != actual]
released = manifest["package"].get("released")
if not isinstance(released, bool) or (released and manifest["package"].get("release_candidate")):
    bad.append("package.released")
    print("MISMATCH package.released: released must be a boolean and a release candidate cannot be marked released")
provisional = manifest.get("frameworks", {}).get("exo", {}).get("provisional", False)
if not isinstance(provisional, bool) or (provisional and released is True):
    bad.append("frameworks.exo.provisional")
    print("MISMATCH frameworks.exo.provisional: it must be a boolean and a released package cannot keep a provisional fork pin")
    checks["frameworks.exo.provisional"] = (provisional, "false when released")
pypi = manifest["package"].get("pypi_published")
if not isinstance(pypi, bool):
    bad.append("package.pypi_published")
    checks["package.pypi_published"] = (pypi, "a boolean")
    print("MISMATCH package.pypi_published: it must be a boolean (true only after the first PyPI publication)")
for k in bad:
    if k in checks:
        print(f"MISMATCH {k}: manifest {checks[k][0]!r}, sources {checks[k][1]!r}")
if bad:
    sys.exit(1)
print("compatibility.json agrees with the sources")
