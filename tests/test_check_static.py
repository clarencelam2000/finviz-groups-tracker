"""Tests for scripts/check_static.py (CI-GATES). Skips when node isn't installed."""
import shutil

import pytest

from scripts import check_static as cs

pytestmark = pytest.mark.skipif(shutil.which("node") is None, reason="node not installed")


def test_inline_scripts_skips_src_and_json():
    html = (
        '<script src="x.js"></script>'
        '<script type="application/ld+json">{"a":1}</script>'
        "<script>let a = 1;</script>"
    )
    assert cs.inline_scripts(html) == ["let a = 1;"]


def write_docs(tmp_path, script, sw="self.addEventListener('install', () => {});", releases='{"current":"x"}'):
    (tmp_path / "index.html").write_text(f"<html><script>{script}</script></html>")
    (tmp_path / "sw.js").write_text(sw)
    (tmp_path / "releases.json").write_text(releases)
    return tmp_path


def test_valid_docs_pass(tmp_path):
    assert cs.run(write_docs(tmp_path, "function f(){ return 1; }")) == []


def test_syntax_error_in_inline_script(tmp_path):
    errors = cs.run(write_docs(tmp_path, "function f(){ return 1; "))
    assert len(errors) == 1 and "inline script #1" in errors[0]


def test_bad_sw_and_json(tmp_path):
    errors = cs.run(write_docs(tmp_path, "let ok = 1;", sw="const = ;", releases="{bad"))
    assert any("sw.js" in e for e in errors)
    assert any("releases.json" in e for e in errors)


def test_real_docs_pass():
    assert cs.run() == []
