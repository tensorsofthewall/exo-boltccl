"""The README as the package long description: relative links and images become absolute URLs of the tagged source.

Used at build time only, as an in-tree scikit-build-core metadata provider (``[tool.scikit-build.metadata.readme]`` in pyproject.toml), so the wheel's
``Description`` is this text. PyPI renders the README outside the repository, where ``branding/...svg`` and ``docs/...md`` would be broken. The target is the
immutable release tag ``v<version>`` (override: ``EXO_BOLTCCL_README_REF``, for example a commit while testing); the repository file itself is not changed.
"""
import os
import posixpath
import re
import tomllib
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
REPO = "https://github.com/tensorsofthewall/exo-boltccl"
RAW = "https://raw.githubusercontent.com/tensorsofthewall/exo-boltccl"
IMAGE_SUFFIXES = (".svg", ".png", ".jpg", ".jpeg", ".gif", ".webp")
_TARGET = re.compile(r'(\]\(|\bsrcset="|\bsrc="|\bhref=")([^)"\s]+)')


def _absolute(target: str, ref: str) -> str:
    if re.match(r"[A-Za-z][A-Za-z0-9+.-]*:", target) or target.startswith(("#", "/", "//")):
        return target  # already absolute (scheme, anchor, or site-rooted)
    path, sep, fragment = target.partition("#")
    path = posixpath.normpath(path)
    base = RAW if path.lower().endswith(IMAGE_SUFFIXES) else f"{REPO}/blob"
    return f"{base}/{ref}/{path}{sep}{fragment}"


def long_description(readme: str, version: str, ref: str = "") -> str:
    ref = ref or f"v{version}"
    return _TARGET.sub(lambda m: m.group(1) + _absolute(m.group(2), ref), readme)


def relative_targets(text: str) -> list:
    """Targets that would not resolve outside the repository (for tests)."""
    return [t for _, t in _TARGET.findall(text) if _absolute(t, "x") != t]


def dynamic_metadata(field, settings=None):
    """scikit-build-core metadata provider entry point."""
    if field != "readme":
        raise ValueError(f"this provider only supplies 'readme', not {field!r}")
    version = tomllib.loads((ROOT / "pyproject.toml").read_text(encoding="utf-8"))["project"]["version"]
    text = long_description((ROOT / "README.md").read_text(encoding="utf-8"), version, os.environ.get("EXO_BOLTCCL_README_REF", ""))
    return {"text": text, "content-type": "text/markdown"}

