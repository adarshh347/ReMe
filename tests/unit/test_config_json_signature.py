"""UTF-8 signatures in configuration files, including inherited files."""

import json

import pytest

from reme.config import resolve_app_config


@pytest.mark.parametrize("signatures", [0, 1])
def test_json_config_accepts_optional_signature_without_rewriting(tmp_path, signatures):
    path = tmp_path / "config.json"
    original = b"\xef\xbb\xbf" * signatures + '{"label": "a\ufeffb"}'.encode()
    path.write_bytes(original)
    modified = path.stat().st_mtime_ns

    assert resolve_app_config(config=str(path), log_config=False) == {"label": "a\ufeffb"}
    assert path.read_bytes() == original
    assert path.stat().st_mtime_ns == modified


def test_inherited_json_signature_and_overrides(tmp_path):
    (tmp_path / "parent.json").write_text('{"service": {"port": 2333, "backend": "http"}}', encoding="utf-8-sig")
    child = tmp_path / "child.yaml"
    child.write_text("extends: parent.json\nservice:\n  port: 8181\n", encoding="utf-8")

    assert resolve_app_config(config=str(child), log_config=False, service={"port": 9000}) == {
        "service": {"port": 9000, "backend": "http"}
    }


@pytest.mark.parametrize("data", [b"\xef\xbb\xbf\xef\xbb\xbf{}", b'\xef\xbb\xbf{"broken":'])
def test_invalid_json_still_fails(tmp_path, data):
    path = tmp_path / "config.json"
    path.write_bytes(data)
    with pytest.raises(json.JSONDecodeError):
        resolve_app_config(config=str(path), log_config=False)
