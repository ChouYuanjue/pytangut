from __future__ import annotations

from pathlib import Path

import pytest

from pytangut import TangutReader

EXAMPLES = Path(__file__).resolve().parents[1] / "examples"


@pytest.fixture(scope="module")
def reader() -> TangutReader:
    return TangutReader()


def test_gold_mica_integrity(reader: TangutReader) -> None:
    assert len(reader.gold) == 503
    for pid, passage in reader.corpus.items():
        ann = reader.annotate(passage["txg"], pid)
        assert ann["method"] == "MiCA"
        assert "".join(t["text"] for t in ann["tokens"]) == passage["txg"]
        for tok in ann["tokens"]:
            assert passage["txg"][tok["start"] : tok["end"]] == tok["text"]


def test_multi_index_lookup_and_homophones(reader: TangutReader) -> None:
    for q, by in [
        ("L0001", "lf"),
        ("swə1", "gx"),
        ("种", "zh"),
        ("seed", "en"),
        ("U+18797", "code"),
        ("𘞗", "form"),
    ]:
        forms = [d["form"] for d in reader.lookup(q, by, limit=100)]
        assert "𘞗" in forms

    homos = reader.homophones("𘞗")
    assert any(h["form"] == "𘞗" for h in homos)


def test_external_dictionary_and_rime_and_ids(tmp_path: Path) -> None:
    ids_file = tmp_path / "ids.txt"
    ids_file.write_text("U+17000\t𗀀\t⿰𘠀𘠁\n", encoding="utf-8")
    r = TangutReader(
        dictionary=EXAMPLES / "custom.json",
        rime=EXAMPLES / "sample.dict.yaml",
        ids=ids_file,
    )
    assert any(d["form"] == "𘞗" for d in r.lookup("seed", by="rime"))
    assert any(d["form"] == "𗀀" for d in r.lookup("𘠀", by="parts"))
    card = r.lookup("𘞗", by="form")[0]
    assert any(e["source"] == "user" for e in card["entries"])


def test_corpus_search_kwic_concordance_syntax_conllu(reader: TangutReader) -> None:
    assert reader.search("lotus_sutra_0001")[0]["id"] == "lotus_sutra_0001"
    kwic_hits = reader.kwic("𗴺", width=6)
    assert len(kwic_hits) >= 1
    assert all(h["match"] == "𗴺" for h in kwic_hits)

    conc = reader.concordance("𗯨𗙏𘝯𘋢𗥤", limit=3)
    assert len(conc) >= 1
    assert conc[0]["shared"]

    syn = reader.syntax("𗗙")
    assert syn and syn[0]["upos"] == "ADP"

    conllu_text = reader.conllu("lotus_sutra_0001")
    assert "# sent_id = lotus_sutra_0001" in conllu_text
    assert "\t" in conllu_text

    stats = reader.stats()
    assert stats["passages"] == 503
    assert stats["lexicon_forms"] > 20000
