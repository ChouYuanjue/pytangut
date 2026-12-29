from __future__ import annotations

import json
from pathlib import Path

from pytangut.cli import main

EXAMPLES = Path(__file__).resolve().parents[1] / "examples"


def test_cli_subcommands(capsys, tmp_path: Path) -> None:
    assert main(["stats"]) == 0
    stats = json.loads(capsys.readouterr().out)
    assert stats["passages"] == 503

    assert main(["lookup", "L0001"]) == 0
    looked = json.loads(capsys.readouterr().out)
    assert looked[0]["form"] == "𘞗"

    assert main(["homophones", "swə1"]) == 0
    homos = json.loads(capsys.readouterr().out)
    assert any(h["form"] == "𘞗" for h in homos)

    assert main(["numeral", "2026"]) == 0
    num = json.loads(capsys.readouterr().out)
    assert num["number"] == 2026
    assert num["zh"] == "二千零二十六"

    assert main(["search", "lotus_sutra_0001"]) == 0
    found = json.loads(capsys.readouterr().out)
    assert found[0]["id"] == "lotus_sutra_0001"

    assert main(["kwic", "𗴺", "--width", "4"]) == 0
    kwic = json.loads(capsys.readouterr().out)
    assert len(kwic) >= 1

    assert main(["concordance", "𗯨𗙏𘝯𘋢𗥤", "--limit", "2"]) == 0
    conc = json.loads(capsys.readouterr().out)
    assert len(conc) >= 1

    assert main(["syntax", "𗗙"]) == 0
    syn = json.loads(capsys.readouterr().out)
    assert syn[0]["upos"] == "ADP"

    assert main(["annotate", "𗴺𘆝𗅋𗍰。"]) == 0
    ann = json.loads(capsys.readouterr().out)
    assert ann["method"] == "dictionary"

    assert main(["gloss", "𗴺𘆝𗅋𗍰。", "--plain"]) == 0
    plain = capsys.readouterr().out
    assert "𗴺" in plain

    assert main(["conllu", "lotus_sutra_0001"]) == 0
    conllu = capsys.readouterr().out
    assert "# sent_id = lotus_sutra_0001" in conllu

    review_path = tmp_path / "rev.tsv"
    assert main(["batch", str(EXAMPLES / "page.jsonl"), "--review", str(review_path)]) == 0
    batch_out = capsys.readouterr().out
    draft_path = tmp_path / "draft.jsonl"
    draft_path.write_text(batch_out, encoding="utf-8")

    html_path = tmp_path / "out.html"
    assert main(["sheet", str(draft_path), str(html_path)]) == 0
    assert html_path.exists()
