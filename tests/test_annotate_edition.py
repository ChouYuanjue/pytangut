from __future__ import annotations

import csv
import json
from pathlib import Path

import pytest

from pytangut import TangutReader, analyze_phonology, run_batch, write_reading_sheet

EXAMPLES = Path(__file__).resolve().parents[1] / "examples"


def test_segmentation_unknowns_and_leipzig_gloss() -> None:
    r = TangutReader()
    sample = "x𗴺𘆝𗅋𗍰。\U00018d7e"
    ann = r.annotate(sample)
    assert ann["method"] == "dictionary"
    assert "".join(t["text"] for t in ann["tokens"]) == sample
    assert ann["unknown"] == [6]

    glossed = r.gloss("𗴺𘆝𗅋𗍰。", lang="en")
    assert len(glossed["tokens"]) == len(glossed["glosses"]) == len(glossed["readings"])
    assert "\n" in glossed["interlinear"]


def test_batch_collation_roundtrip_and_sheet(tmp_path: Path) -> None:
    review_tsv = tmp_path / "first.tsv"
    draft_jsonl = tmp_path / "draft.jsonl"
    html_out = tmp_path / "reading.html"

    rows = run_batch(EXAMPLES / "page.jsonl", review_tsv=review_tsv, lang="en")
    assert len(rows) >= 1
    assert review_tsv.exists()

    with draft_jsonl.open("w", encoding="utf-8") as f:
        for row in rows:
            f.write(json.dumps(row, ensure_ascii=False) + "\n")

    write_reading_sheet(html_out, draft_jsonl)
    html_text = html_out.read_text(encoding="utf-8")
    assert "PYTANGUT" in html_text
    assert "Export edits.tsv" in html_text

    # Edit review TSV and re-import
    with review_tsv.open("r", encoding="utf-8-sig", newline="") as f:
        tsv_rows = list(csv.DictReader(f, delimiter="\t"))
    tsv_rows[0]["revision"] = "custom revision"
    tsv_rows[0]["note"] = "checked against edition A"
    edited_tsv = tmp_path / "edits.tsv"
    with edited_tsv.open("w", encoding="utf-8-sig", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=list(tsv_rows[0].keys()), delimiter="\t")
        writer.writeheader()
        writer.writerows(tsv_rows)

    revised = run_batch(EXAMPLES / "page.jsonl", edits_tsv=edited_tsv)
    assert revised[0]["final"] == "custom revision"
    assert revised[0]["note"] == "checked against edition A"

    # Tampering source text hash should fail staleness check
    tsv_rows[0]["sha256"] = "0" * 64
    stale_tsv = tmp_path / "stale.tsv"
    with stale_tsv.open("w", encoding="utf-8-sig", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=list(tsv_rows[0].keys()), delimiter="\t")
        writer.writeheader()
        writer.writerows(tsv_rows)
    with pytest.raises(ValueError, match="Stale edit"):
        run_batch(EXAMPLES / "page.jsonl", edits_tsv=stale_tsv)


def test_optional_phonology_adapter() -> None:
    pytest.importorskip("tgtortho")
    assert analyze_phonology("tśhə¹")["alternate"] == "tɕʰɨ˥˨"
