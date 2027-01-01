"""PyPI preparation: metadata, long description, wheel staging, the Trusted Publishing workflow and the no-sdist decision. Static; no network, no upload."""
import hashlib
import json
import os
import pathlib
import re
import sys
import tomllib

import pytest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.append(os.path.join(ROOT, "tools"))  # appended: the installed exo_boltccl must stay the one that is imported

import pypi_readme  # noqa: E402
import stage_pypi_upload  # noqa: E402

PYPROJECT = tomllib.load(open(os.path.join(ROOT, "pyproject.toml"), "rb"))
PROJECT = PYPROJECT["project"]
MANIFEST = json.load(open(os.path.join(ROOT, "compatibility.json")))
WORKFLOW_PATH = os.path.join(ROOT, ".github", "workflows", "publish-pypi.yml")
pytestmark = pytest.mark.skipif(not os.path.isfile(WORKFLOW_PATH), reason="repository checkout only (the clean-install job tests a copy without .github)")


def _read(*p):
    return open(os.path.join(ROOT, *p), encoding="utf-8").read()


def test_metadata_is_complete_and_has_no_run_time_dependency():
    assert PROJECT["name"] == "exo-boltccl" and PROJECT["dependencies"] == []   # exo itself comes from the fork, never from PyPI
    assert "readme" in PROJECT["dynamic"] and "readme" not in PROJECT
    assert PROJECT["license"] == "Apache-2.0" and PROJECT["license-files"] == ["LICENSE"]
    assert PROJECT["urls"]["Documentation"] == "https://boltccl.tensorsofthewall.com/projects/exo/en/latest/"
    assert PROJECT["requires-python"] == ">=3.13"
    trove = pytest.importorskip("trove_classifiers")
    assert set(PROJECT["classifiers"]) <= trove.classifiers
    assert not any(c.startswith("License ::") for c in PROJECT["classifiers"])   # PEP 639: the licence is the expression only
    assert PYPROJECT["tool"]["scikit-build"]["metadata"]["readme"] == {"provider": "pypi_readme", "provider-path": "tools"}


def test_long_description_has_no_relative_targets_and_points_at_the_tag():
    text = pypi_readme.long_description(_read("README.md"), "0.6.0")
    assert not pypi_readme.relative_targets(text)
    assert "https://raw.githubusercontent.com/tensorsofthewall/exo-boltccl/v0.6.0/branding/lockups/" in text
    assert "https://github.com/tensorsofthewall/exo-boltccl/blob/v0.6.0/docs/getting-started/install.md" in text
    assert pypi_readme.long_description(text, "0.6.0") == text   # idempotent: absolute targets stay
    assert pypi_readme.long_description("[a](#x) [b](https://e.org/x) ![i](img/a.png#f)", "1.0.0", "abc") == (
        "[a](#x) [b](https://e.org/x) ![i](https://raw.githubusercontent.com/tensorsofthewall/exo-boltccl/abc/img/a.png#f)")
    provided = pypi_readme.dynamic_metadata("readme")
    assert provided["content-type"] == "text/markdown" and not pypi_readme.relative_targets(provided["text"])
    with pytest.raises(ValueError):
        pypi_readme.dynamic_metadata("version")


def test_no_sdist_by_design_and_a_source_build_without_boltccl_says_why():
    cmake = _read("CMakeLists.txt")
    assert "find_package(BoltCCL 0.9.0 CONFIG QUIET)" in cmake and "ships no source distribution" in cmake and "BOLTCCL_ROOT" in cmake
    assert not any(a.endswith((".tar.gz", ".zip")) for a in MANIFEST["release_assets"])
    assert "no sdist" in stage_pypi_upload.__doc__.lower() or "source distribution" in stage_pypi_upload.__doc__


def _assets(tmp_path, names, sums=True, tamper=None):
    d = tmp_path / "assets"
    d.mkdir()
    lines = []
    for n in names:
        (d / n).write_bytes(n.encode())
        lines.append(f"{hashlib.sha256((d / n).read_bytes()).hexdigest()}  {n}")
    if tamper:
        (d / tamper).write_bytes(b"changed")
    if sums:
        (d / "SHA256SUMS").write_text("\n".join(lines) + "\n")
    return d


def _release_names(version="0.6.0"):
    return [a.format(version=version) for a in MANIFEST["release_assets"]]


def _stage(tmp_path, names, tag="v0.6.0", **kw):
    return stage_pypi_upload.stage(_assets(tmp_path, names, **kw), tag, tmp_path / "dist", pathlib.Path(ROOT) / "compatibility.json")


def test_staging_accepts_exactly_the_manifest_wheels_and_never_stages_an_sdist(tmp_path):
    names = _release_names() + ["exo_boltccl-0.6.0.tar.gz"]   # an sdist among the assets is ignored, never copied
    staged = _stage(tmp_path, names)
    assert len(staged) == 2 and all(w.endswith(".whl") for w in staged)
    assert sorted(os.listdir(tmp_path / "dist")) == sorted(staged)


@pytest.mark.parametrize("case", ["no-sums", "tampered", "linux_tag", "missing-wheel", "extra-wheel", "wrong-tag", "not-a-tag"])
def test_staging_refuses(tmp_path, case):
    names = _release_names()
    kw, tag = {}, "v0.6.0"
    wheel = next(n for n in names if "manylinux" in n)
    if case == "no-sums":
        kw["sums"] = False
    elif case == "tampered":
        kw["tamper"] = wheel
    elif case == "linux_tag":
        names = [n.replace("manylinux_2_24_x86_64.manylinux_2_28_x86_64", "linux_x86_64") if n == wheel else n for n in names]
    elif case == "missing-wheel":
        names.remove(wheel)
    elif case == "extra-wheel":
        names.append("exo_boltccl-0.6.0-cp312-cp312-macosx_14_0_arm64.whl")
    elif case == "wrong-tag":
        tag = "v0.6.1"
    elif case == "not-a-tag":
        tag = "main"
    with pytest.raises(SystemExit) as e:
        _stage(tmp_path, names, tag=tag, **kw)
    assert "REFUSED" in str(e.value)
    assert not (tmp_path / "dist").exists() or not os.listdir(tmp_path / "dist")


def test_publish_workflow_is_manual_pinned_and_least_privilege():
    workflow = open(WORKFLOW_PATH).read()
    assert re.search(r"^on:\n  workflow_dispatch:", workflow, re.M) and "pull_request" not in workflow and "push:" not in workflow and "schedule" not in workflow
    assert "cancel-in-progress: false" in workflow
    top = workflow.split("\njobs:")[0]
    assert "permissions:\n  contents: read" in top and "id-token" not in top   # OIDC only in the upload job
    jobs = workflow.split("\njobs:")[1]
    assert jobs.count("id-token: write") == 1 and jobs.index("id-token: write") > jobs.index("publish:")
    assert "environment:" in jobs and "${{ inputs.index }}" in jobs
    assert "- testpypi" in workflow and "- pypi" in workflow
    uses = re.findall(r"uses: (\S+)@(\S+)", workflow)
    assert uses and all(re.fullmatch(r"[0-9a-f]{40}", sha) for _, sha in uses), uses
    assert "pypa/gh-action-pypi-publish" in {u for u, _ in uses}
    for block in re.findall(r"run: \|\n((?:          .*\n)+)", workflow):   # no input expression is interpolated into a shell script
        assert "${{" not in block, block
    assert "gh release download" in workflow and "SHA256SUMS" in workflow and "stage_pypi_upload.py" in workflow and "gh attestation verify" in workflow
    assert "python -m build" not in workflow and "*.tar.gz" not in workflow   # nothing is rebuilt, no sdist is fetched
    assert "PYPI_TOKEN" not in workflow and "password:" not in workflow


def test_publishing_is_documented_for_the_maintainer_without_secrets():
    text = _read("RELEASE.md")
    for needle in ("pending publisher", "publish-pypi", "yank", "testpypi", "Trusted Publishing"):
        assert needle.lower() in text.lower(), needle
    assert not re.search(r"pypi-[A-Za-z0-9_-]{20,}", text)
