import ast
import importlib.util
from pathlib import Path

import pytest

_CANDIDATES = [
    Path(__file__).resolve().parents[2] / "scripts" / "pa03_schema.py",
    Path("/repo/scripts/pa03_schema.py"),
]
SCHEMA_SCRIPT = next((p for p in _CANDIDATES if p.is_file()), _CANDIDATES[0])
SPEC = importlib.util.spec_from_file_location("pa03_schema", SCHEMA_SCRIPT)
assert SPEC is not None and SPEC.loader is not None
pa03_schema = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(pa03_schema)


def _expr(source: str) -> ast.AST:
    return ast.parse(source, mode="eval").body


def test_format_default_handles_literals_calls_and_callables() -> None:
    assert pa03_schema.format_default(None) == "—"
    assert pa03_schema.format_default(_expr("None")) == "—"
    assert pa03_schema.format_default(_expr("True")) == "true"
    assert pa03_schema.format_default(_expr("False")) == "false"
    assert pa03_schema.format_default(_expr("'USER'")) == "USER"
    assert pa03_schema.format_default(_expr("0")) == "0"
    assert pa03_schema.format_default(_expr("-1")) == "-1"
    assert pa03_schema.format_default(_expr("func.now()")) == "now()"
    assert pa03_schema.format_default(_expr("uuid.uuid4")) == "uuid.uuid4"
    assert pa03_schema.format_default(_expr("uuid4")) == "uuid4"


def test_format_default_rejects_arbitrary_expressions() -> None:
    with pytest.raises(TypeError):
        pa03_schema.format_default(_expr("1 + 2"))


def test_extract_parses_core_and_media_assets_models() -> None:
    extracted = pa03_schema.extract()
    assert extracted["core_table_count"] == 9
    assert extracted["core_column_count"] == 62
    assert extracted["core_fk_count"] == 13

    media_table = next(
        t for t in extracted["supplementary_tables"] if t["name"] == "media_assets"
    )
    id_col = next(c for c in media_table["columns"] if c["name"] == "id")
    assert id_col["type"] == "UUID"
    assert id_col["nullable"] is False
    assert id_col["default"] == "uuid.uuid4 / —"
