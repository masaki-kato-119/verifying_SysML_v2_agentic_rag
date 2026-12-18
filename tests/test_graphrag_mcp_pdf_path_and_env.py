"""GraphRAG/mcp_server.py の PDF のパスの制限と、環境変数のツール（graph_rag の PYTHON_ISSUES.md の P-2）。

以前は、process_pdf・process_pdf_and_save・get_pdf_metadata が任意のパスのファイルを読み、
is_env_set・get_env_masked が任意の環境変数の値の先頭と末尾の 4 文字を返していた。
"""

import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "GraphRAG"))

import mcp_server  # noqa: E402


@pytest.fixture
def allowed(monkeypatch, tmp_path):
    base = tmp_path / "allowed"
    base.mkdir()
    monkeypatch.setattr(mcp_server, "ALLOWED_PDF_DIR", base)
    return base


def test_default_allowed_pdf_dir_is_the_parent_of_the_project_root():
    from graphrag import config

    if config._ALLOWED_PDF_DIR_ENV:
        pytest.skip("GRAPHRAG_ALLOWED_PDF_DIR is set")
    assert config.ALLOWED_PDF_DIR == config.PROJECT_ROOT.parent


def test_check_pdf_path_allows_a_pdf_under_the_allowed_dir(allowed):
    mcp_server.check_pdf_path(str(allowed / "sub" / "doc.PDF"))


@pytest.mark.parametrize("name", ["outside.pdf", "allowed/../outside.pdf"])
def test_check_pdf_path_rejects_a_path_outside_the_allowed_dir(allowed, name):
    with pytest.raises(ValueError, match="許可されていないパス"):
        mcp_server.check_pdf_path(str(allowed.parent / name))


def test_check_pdf_path_rejects_a_file_that_is_not_a_pdf(allowed):
    with pytest.raises(ValueError, match="PDF ではないファイル"):
        mcp_server.check_pdf_path(str(allowed / "secret.txt"))


@pytest.mark.parametrize("tool", ["process_pdf", "process_pdf_and_save", "get_pdf_metadata"])
def test_pdf_tools_refuse_a_file_outside_the_allowed_dir(allowed, tool):
    outside = allowed.parent / "outside.pdf"
    outside.write_bytes(b"%PDF-1.4\n")

    result = mcp_server.tool_fn(getattr(mcp_server, tool))(pdf_filepath=str(outside))

    assert result["success"] is False
    assert "許可されていないパス" in result["error"]


def test_env_tools_report_presence_without_any_part_of_the_value(monkeypatch):
    monkeypatch.setenv("GRAPHRAG_TEST_SECRET", "sk-0123456789abcdef")
    monkeypatch.delenv("GRAPHRAG_TEST_MISSING", raising=False)

    assert mcp_server.tool_fn(mcp_server.is_env_set)(var_name="GRAPHRAG_TEST_SECRET") == {
        "name": "GRAPHRAG_TEST_SECRET", "present": True, "value_masked": None,
    }
    assert mcp_server.tool_fn(mcp_server.is_env_set)(var_name="GRAPHRAG_TEST_MISSING") == {
        "name": "GRAPHRAG_TEST_MISSING", "present": False, "value_masked": None,
    }
    assert mcp_server.tool_fn(mcp_server.get_env_masked)(var_name="GRAPHRAG_TEST_SECRET") == {
        "name": "GRAPHRAG_TEST_SECRET", "present": True, "value": None,
    }
