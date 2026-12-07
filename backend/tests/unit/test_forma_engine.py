"""Tests for the optional Forma engine integration."""
import uuid

import pytest

from app.schemas.chat import ChatRequest
from app.services.llm.base import extract_script
from app.utils.sandbox import SandboxViolation, validate_forma_script

GOOD = 'units("mm")\nplate = box(40, 30, 5) | cut(cyl(4, 10), at=[(10, 10, 0)])\n'

FORMA_RESPONSE = "Here you go:\n```forma\n" + GOOD + "```\n"


def test_extract_forma_block():
    assert extract_script(FORMA_RESPONSE, "forma") == GOOD.strip()


def test_extract_forma_ignores_python_block():
    assert extract_script("```python\nimport cadquery as cq\n```", "forma") is None


def test_extract_cadquery_unchanged():
    assert extract_script("```python\nx = 1\n```", "cadquery") == "x = 1"


def test_valid_forma_passes():
    validate_forma_script(GOOD)


@pytest.mark.parametrize("script", [
    "",
    'a = load("/etc/passwd")',
    'a = load ("x.glb")',
    'text3d("../../etc/passwd")',
    'a = box(1,1,1) | cut(load("secret.stl"))',
    "a = box(1,1,1)\x00",
])
def test_bad_forma_rejected(script):
    with pytest.raises(SandboxViolation):
        validate_forma_script(script)


def test_forma_too_large():
    with pytest.raises(SandboxViolation, match="exceeds maximum size"):
        validate_forma_script("a = box(1,1,1)\n" * 10_000)


def test_chat_request_engine_default_and_validation():
    sid = str(uuid.uuid4())
    assert ChatRequest(session_id=sid, message="hi").engine == "cadquery"
    assert ChatRequest(session_id=sid, message="hi", engine="forma").engine == "forma"
    with pytest.raises(ValueError):
        ChatRequest(session_id=sid, message="hi", engine="blender")
