"""End-to-end: run a real Forma script through the executor (skipped without Node/Forma)."""
import uuid

import pytest

from app.config import settings
from app.services import forma_engine
from app.utils.file_manager import job_forma_script_path, job_preview_path, job_stl_path

pytestmark = pytest.mark.skipif(
    not forma_engine.forma_available(), reason="Forma CLI (npx forma-3d) not available"
)

SCRIPT = 'units("mm")\nplate = box(40, 30, 5) | cut(cyl(4, 10), at=[(10, 10, 0)])\n'


@pytest.mark.asyncio
async def test_execute_forma_script_produces_stl_and_preview(tmp_path, monkeypatch):
    monkeypatch.setattr(settings, "storage_dir", tmp_path)
    job_id = str(uuid.uuid4())
    job_forma_script_path(job_id).write_text(SCRIPT, encoding="utf-8")

    result = await forma_engine.execute_forma_script(job_id)

    assert result.success, result.stderr
    assert result.stl_exists
    assert job_stl_path(job_id).stat().st_size > 0
    assert job_preview_path(job_id).exists()


@pytest.mark.asyncio
async def test_execute_forma_script_reports_syntax_error(tmp_path, monkeypatch):
    monkeypatch.setattr(settings, "storage_dir", tmp_path)
    job_id = str(uuid.uuid4())
    job_forma_script_path(job_id).write_text("a = box(1,1", encoding="utf-8")

    result = await forma_engine.execute_forma_script(job_id)

    assert not result.success
    assert not result.stl_exists


def test_forma_system_prompt_contains_spec():
    prompt = forma_engine.forma_system_prompt()
    assert "```forma" in prompt
    assert "box(" in prompt
