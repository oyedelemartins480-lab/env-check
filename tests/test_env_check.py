import pytest

from env_check.cli import main
from env_check.dotenv import parse
from env_check.scan import scan


@pytest.fixture
def project(tmp_path):
    (tmp_path / "app.py").write_text(
        'import os\n'
        'KEY = os.environ["SECRET_KEY"]\n'
        'DB = os.getenv("DATABASE_URL")\n'
        'DEBUG = os.environ.get("DEBUG", "0")\n'
        'os.environ["SET_BY_US"] = "1"\n'
        '# os.getenv("IN_A_COMMENT")\n'
        'TEXT = "os.getenv(\'IN_A_STRING\')"\n')
    (tmp_path / "web").mkdir()
    (tmp_path / "web/api.ts").write_text(
        "const a = import.meta.env.VITE_API_URL\nconst b = process.env['PORT'] || 3000\n// process.env.OLD\n")
    (tmp_path / "node_modules").mkdir()
    (tmp_path / "node_modules/x.js").write_text("process.env.NOT_MINE")
    return tmp_path


def test_scan_reads_code_not_text(project):
    found = scan(project)
    assert set(found) == {"SECRET_KEY", "DATABASE_URL", "DEBUG", "VITE_API_URL", "PORT"}
    assert {n for n, u in found.items() if u["optional"]} == {"DEBUG", "PORT"}
    assert found["SECRET_KEY"]["where"] == ["app.py:2"]


def test_dotenv_syntax(tmp_path):
    f = tmp_path / ".env"
    f.write_text('# note\nexport A=1\nB = "two # not a comment" # but this is\nC=abc#def\nD=x # y\nE=\nF=#z\nA=2\nnonsense\n')
    values, dup = parse(f)
    assert values == {"A": "2", "B": "two # not a comment", "C": "abc#def", "D": "x", "E": "", "F": ""}
    assert dup == ["A"]


def test_reports_missing_and_empty(project, capsys):
    (project / ".env").write_text("SECRET_KEY=\nDATABASE_URL=x\nLEFTOVER=1\n")
    assert main([str(project)]) == 1
    out = capsys.readouterr().out
    assert "empty     SECRET_KEY" in out and "missing   VITE_API_URL" in out
    assert "unused    LEFTOVER" in out
    assert "missing   DEBUG" not in out  # it has a default


def test_values_are_never_printed(project, capsys):
    (project / ".env").write_text("SECRET_KEY=hunter2\nLEFTOVER=swordfish\nSECRET_KEY=hunter3\n")
    main([str(project)])
    out = capsys.readouterr().out
    assert "hunter" not in out and "swordfish" not in out


def test_write_example_then_ci_passes(project, capsys):
    (project / ".env.example").write_text("SECRET_KEY=")
    assert main([str(project), "--ci"]) == 1
    main([str(project), "--write-example", "--ci"])
    assert main([str(project), "--ci"]) == 0
    assert (project / ".env.example").read_text().startswith("SECRET_KEY=\nDATABASE_URL=\n")


def test_all_good(project):
    (project / ".env").write_text("SECRET_KEY=a\nDATABASE_URL=b\nVITE_API_URL=c\n")
    assert main([str(project)]) == 0


def test_files_saved_with_a_bom_are_still_scanned(tmp_path):
    (tmp_path / "app.py").write_text('import os\nos.environ["BOM_KEY"]\n', encoding="utf-8-sig")
    assert set(scan(tmp_path)) == {"BOM_KEY"}
