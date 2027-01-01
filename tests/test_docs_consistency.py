"""Documentation contract checks: the documented environment variables, versions and requirements match the code and the manifest."""
import json
import os
import re
from pathlib import Path

import pytest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def _read(*parts):
    with open(os.path.join(ROOT, *parts)) as f:
        return f.read()


def _source_env_vars():
    if not os.path.isdir(os.path.join(ROOT, "src")):
        pytest.skip("the package sources are not in this copy (the clean-install job strips them so the installed wheel is imported)")
    names = set()
    for base in ("exo_boltccl", "src"):
        for dirpath, _, files in os.walk(os.path.join(ROOT, base)):
            for name in files:
                if name.endswith((".py", ".c", ".h")):
                    with open(os.path.join(dirpath, name), errors="ignore") as f:
                        names.update(re.findall(r'"(EXO_BOLTCCL_[A-Z0-9_]+)"', f.read()))
    return names


def test_environment_variables_read_by_the_code_are_documented():
    page = _read("docs", "reference", "configuration.md")
    documented = set(re.findall(r"`(EXO_BOLTCCL_[A-Z0-9_]+)`", page))
    missing = {v for v in _source_env_vars() if v not in documented}
    assert not missing, f"environment variables read by the code but not documented: {sorted(missing)}"


def test_documented_environment_variables_exist():
    page = _read("docs", "reference", "configuration.md")
    documented = set(re.findall(r"`(EXO_BOLTCCL_[A-Z0-9_]+)`", page))
    alias = {"EXO_BOLTCCL_STEP_ACTIVITY"}  # documented as an alias in the same row as EXO_BOLTCCL_ACTIVITY_MODE
    stale = {v for v in documented if v not in _source_env_vars() and v not in alias}
    assert not stale, f"documented environment variables that the code does not read: {sorted(stale)}"


def test_versions_in_the_docs_match_the_manifest_and_no_stale_requirements_remain():
    manifest = json.loads(_read("compatibility.json"))
    version = manifest["package"]["development_version"]
    compat = _read("docs", "reference", "compatibility.md")
    install = _read("docs", "getting-started", "install.md")
    assert version in compat and version in install
    minimum = manifest["requires_boltccl"]["minimum_package"]
    for name in ("CONTRIBUTING.md", "AGENTS.md"):
        text = _read(name)
        assert not re.search(r"BoltCCL[^\n]{0,40}(>=|>= ?)\s?0\.5\b", text), f"{name} still names the old BoltCCL 0.5 requirement"
        assert minimum in text, f"{name} should state the minimum BoltCCL package {minimum}"
    assert "there is no public 0.5" not in install  # historical wording: the requirement is simply BoltCCL 0.6.0 or newer


def test_docs_do_not_claim_registry_publication_or_editable_only():
    install = _read("docs", "getting-started", "install.md")
    assert "not published on PyPI or TestPyPI" in install
    assert "test.pypi.org" not in install and "pip install --pre" not in install
    assert "does **not** need an editable install" in install


def test_the_discovery_workaround_is_documented():
    two_host = _read("docs", "guides", "two-host.md")
    assert "ssh -tt" in two_host and "52413" in two_host
    assert "not architectural requirements" in two_host


def test_the_exo_base_is_recorded_consistently_and_stale_bases_are_gone():
    manifest = json.loads(_read("compatibility.json"))
    base = manifest["frameworks"]["exo"]["upstream_base"]
    compat = _read("docs", "reference", "compatibility.md")
    assert base in compat and base[:8] in _read("docs", "getting-started", "install.md") and base[:8] in _read("README.md")
    for name in ("README.md", "docs/reference/compatibility.md", "docs/getting-started/install.md", "docs/project/limitations.md"):
        text = _read(*name.split("/"))
        assert "14 commits" not in text, f"{name} still counts the old integration series"
    assert "21a54c5e" in compat and "re-derived" in compat   # named only as the history of the series
    assert not [v for v in manifest["validated_configurations"] if "boltccl_wire_protocol_at_validation" in v]


def test_the_exo_fork_tag_is_the_published_anchor():
    manifest = json.loads(_read("compatibility.json"))
    exo = manifest["frameworks"]["exo"]
    assert exo["fork"] == "tensorsofthewall/exo-fork" and exo["fork_tag"] == "boltccl-integration-v4"
    assert re.fullmatch(r"[0-9a-f]{40}", exo["fork_revision"])
    assert exo["upstream_base"] == "a60b95698ca81737d367443674dd5563cbc9559b"
    assert exo["adapter_pin"] == "exo-boltccl==" + manifest["package"]["development_version"]
    historical = {h["fork_tag"]: h for h in exo["historical_integrations"]}
    assert historical["tbccl-integration-v3"]["fork_revision"] == "4724b8bfa1ee3a58faa7832ddc0d6609eb1d6da0"
    assert historical["tbccl-integration-v2"]["fork_revision"] == "d1497b28b89618172d273e70e9ac7992811635f5"
    assert historical["tbccl-integration-v1"]["fork_revision"] == "1416807b46efd87c3601c69ce5784f51c9dd4c75"
    for h in historical.values():
        assert h["adapter_distribution"] == "exo-tbccl" and h["adapter_version"] == "0.3.0" and h["adapter_import_name"] == "exo_tbccl"
    for name in ("README.md", "docs/reference/compatibility.md", "docs/getting-started/install.md"):
        text = _read(*name.split("/"))
        assert exo["fork_tag"] in text, f"{name} does not name the exo fork tag"
        assert ("/mnt" + "/BigChonk") not in text and "has not been published" not in text and "not yet published" not in text
    compat = _read("docs", "reference", "compatibility.md")
    if exo.get("provisional") is True:
        assert "provisional" in compat   # the commit may not be stated as final before the tag exists
    else:
        assert exo["fork_revision"] in compat
    # the commit of a provisional pin stays out of the user-facing install pages
    if exo.get("provisional") is True:
        for name in ("README.md", "docs/getting-started/install.md"):
            assert exo["fork_revision"] not in _read(*name.split("/")), name


def test_the_former_distribution_is_named_correctly_and_never_as_an_exo_boltccl_wheel():
    """exo-tbccl 0.3.0 is the wheel of the historical tags; no exo-boltccl 0.3.x wheel exists."""
    for name in ("README.md", "docs/getting-started/install.md", "docs/reference/compatibility.md", "docs/guides/verify-active.md", "MAINTENANCE.md"):
        text = _read(*name.split("/"))
        assert not re.search(r"exo[-_]boltccl[ -]0\.[1-5]\.\d|exo_boltccl-0\.[1-5]\.\d", text), f"{name} names an exo-boltccl wheel older than 0.6.0"
    install = _read("docs", "getting-started", "install.md")
    assert "exo-tbccl" in install and "uv pip uninstall --python .venv/bin/python exo-tbccl" in install
    assert "exo_tbccl-0.3.0-" in install   # the historical v1 wheel, under Legacy only
    legacy = install[install.index("### Legacy"):]
    assert "tbccl-integration-v1" in legacy and "Legacy" in install


def test_pypi_is_described_as_planned_until_the_manifest_says_it_is_published():
    manifest = json.loads(_read("compatibility.json"))
    published = manifest["package"]["pypi_published"]
    assert isinstance(published, bool)
    if published:
        return
    pattern = re.compile(r"(?:uv\s+)?pip\s+install\b[^\n]*\bexo-boltccl\b(?![-=_./])(?!==)")
    names = ["README.md", "RELEASE.md", "MAINTENANCE.md"] + sorted(p.relative_to(ROOT).as_posix() for p in Path(ROOT, "docs").rglob("*.md") if "validation" not in p.parts and "adr" not in p.parts)
    for name in names:
        lines = _read(*name.split("/")).splitlines()
        for n, line in enumerate(lines):
            if pattern.search(line) and "uninstall" not in line:
                window = " ".join(lines[max(0, n - 6): n + 6]).lower()
                assert any(w in window for w in ("planned", "not yet published", "after the first pypi publication", "after publication")), f"{name}:{n + 1} documents a PyPI install as available: {line.strip()}"


def test_documented_wheel_urls_name_the_current_release():
    manifest = json.loads(_read("compatibility.json"))
    version = manifest["package"]["development_version"]
    for name in (("README.md",), ("docs", "getting-started", "install.md")):
        text = _read(*name)
        urls = [u for u in re.findall(r"https://github\.com/tensorsofthewall/exo-boltccl/releases/download/\S+?\.whl", text) if "/download/v0.3.0/exo_tbccl-0.3.0-" not in u]   # the historical exo-tbccl wheel of v1 is the only exception
        assert len(urls) >= 2, name
        for url in urls:
            assert f"/download/v{version}/exo_boltccl-{version}-cp313-cp313-" in url, url
        assert any("manylinux_2_24_x86_64.manylinux_2_28_x86_64.whl" in u for u in urls)
        assert any("macosx_14_0_arm64.whl" in u for u in urls)


def test_install_commands_default_to_the_extra_and_keep_the_legacy_wheel_path():
    for name in (("README.md",), ("docs", "getting-started", "install.md")):
        text = _read(*name)
        assert "<exo venv>" not in text, name
        wheel_lines = [ln for ln in text.splitlines() if "uv pip install" in ln and ("exo_boltccl-" in ln or "exo_tbccl-" in ln)]
        assert wheel_lines
        for ln in wheel_lines:
            assert "--no-deps" in ln and "--python .venv/bin/python" in ln, ln
        assert "boltccl-integration-v4" in text and "--extra boltccl" in text and "pending" not in text.lower()
        assert "--inexact" in text
    install = _read("docs", "getting-started", "install.md")
    assert "tbccl-integration-v1" in install and "Legacy" in install


def test_two_host_guide_states_prerequisites_that_a_first_run_trips_over():
    text = _read("docs", "guides", "two-host.md")
    for needle in ("Before you start", "IPv6 link-local", "EXO_OFFLINE=true", "mlx-community--Qwen3-0.6B-8bit", "Shutting down"):
        assert needle in text, needle
    assert "setup_boltccl" not in text
