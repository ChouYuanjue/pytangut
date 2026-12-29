"""Multi-source Tangut lexicon, annotation, Leipzig glossing, and corpus reader."""

from __future__ import annotations

import re
from collections import defaultdict
from pathlib import Path
from typing import Any

from .corpus import DATA_DIR, TangutCorpus, read_json_asset
from .script import (
    codepoints,
    from_codepoint,
    has_tangut,
    is_tangut_ideograph,
    normalize_key,
    normalize_sound,
)


class TangutReader:
    """Unified offline Tangut computational linguistics reader.

    Combines multi-source lexical indices (TangutData, Chinese/English Wiktionary,
    optional user JSON dictionaries, TangutIDS, and Rime plain-text dictionaries)
    with the bundled UD Tangut-MiCA corpus, dynamic-programming segmentation,
    interlinear glossing, KWIC, and n-gram concordance retrieval.
    """

    def __init__(
        self,
        *,
        ids: str | Path | None = None,
        dictionary: str | Path | None = None,
        rime: str | Path | None = None,
        data_dir: Path | None = None,
    ) -> None:
        base = data_dir or DATA_DIR
        self.corpus_store = TangutCorpus(base)
        self.gold = self.corpus_store.gold
        self.corpus = self.corpus_store.passages
        self.fold = self.corpus_store.fold
        self.freq = self.corpus_store.token_freq

        self.entries: dict[str, list[dict[str, Any]]] = defaultdict(list)
        self.lf: dict[str, list[str]] = defaultdict(list)
        self.pron: dict[str, list[str]] = defaultdict(list)
        self.parts: dict[str, str] = {}
        self.codes: dict[str, list[str]] = defaultdict(list)
        self.rime: dict[str, list[str]] = defaultdict(list)
        self.reverse: dict[str, dict[str, list[str]]] = {
            "zh": defaultdict(list),
            "en": defaultdict(list),
        }
        self.maxlen = 1

        if rime is not None:
            self._load_rime(Path(rime))
        if dictionary is not None:
            for r in read_json_asset(Path(dictionary)):
                self._add(
                    {
                        "txg": r.get("txg") or r.get("word") or r.get("character"),
                        "zh": r.get("zh", r.get("senses", [])),
                        "en": r.get("en", []),
                        "gx": r.get("gx", ""),
                        "source": "user",
                    }
                )
        for row in read_json_asset(base / "entries.gz"):
            self._add({**row, "source": "TangutData"})
        for r in read_json_asset(base / "lexicon.json"):
            self._add(
                {
                    "txg": r["txg"],
                    "zh": r["senses"],
                    "en": [],
                    "source": "Wiktionary zh",
                    "rev": r["rev"],
                }
            )
        for r in read_json_asset(base / "english-lexicon.json")["records"]:
            self._add(
                {
                    "txg": r["txg"],
                    "zh": r.get("zh", []),
                    "en": r["en"],
                    "source": "Wiktionary en",
                }
            )
        if ids is not None:
            self._load_ids(Path(ids))

    def _load_rime(self, path: Path) -> None:
        with path.open("r", encoding="utf-8-sig") as handle:
            for row in handle:
                if row.strip() == "...":
                    break
            for row in handle:
                if row.startswith("#"):
                    continue
                fields = row.rstrip().split("\t")
                if len(fields) >= 2 and has_tangut(fields[0]):
                    self.codes[fields[0]].append(fields[1])
                    self.rime[fields[1]].append(fields[0])
        if not self.codes:
            raise ValueError("Expected a Rime dictionary with Tangut text and code columns")

    def _load_ids(self, path: Path) -> None:
        with path.open("r", encoding="utf-8-sig") as handle:
            for row in handle:
                if not row.strip() or row.startswith("#"):
                    continue
                code, ch, parts, *_ = row.strip().split("\t")
                if int(code.removeprefix("U+"), 16) != ord(ch):
                    raise ValueError(f"IDS code point mismatch: {code} vs {ch!r}")
                self.parts[ch] = parts

    def _add(self, row: dict[str, Any]) -> None:
        t = row["txg"]
        if not t or not isinstance(t, str):
            raise ValueError("Missing dictionary form")
        self.maxlen = max(len(t), self.maxlen)
        for lang in ("zh", "en"):
            senses = row[lang]
            if isinstance(senses, str):
                senses = row[lang] = [senses]
            for sense in senses:
                for fragment in [sense, *re.split(r"[,，;；/、]", sense)]:
                    val = normalize_key(fragment).translate(self.fold)
                    if val:
                        self.reverse[lang][val].append(t)
        if row.get("gx"):
            self.pron[normalize_sound(row["gx"])].append(t)
        if row.get("lf"):
            self.lf[str(row["lf"]).upper()].append(t)
        self.entries[t].append(row)

    def card(self, form: str) -> dict[str, Any]:
        """Return a unified lexical, orthographic, and corpus card for ``form``."""
        return {
            "form": form,
            "codepoints": codepoints(form),
            "entries": self.entries.get(form, []),
            "ids": self.parts.get(form),
            "input_codes": self.codes.get(form, []),
            "corpus_tokens": self.freq.get(form, 0),
            "syntax_patterns": self.corpus_store.syntax(form, limit=5),
        }

    def lookup(self, query: str, by: str = "auto", limit: int = 30) -> list[dict[str, Any]]:
        """Look up Tangut forms across script, codepoint, LF, GX, zh/en, IDS, or Rime indices."""
        q = query.strip()
        if not q or limit < 1:
            raise ValueError("Use a nonempty query and a positive limit")
        if by == "auto":
            if q.upper().startswith("U+"):
                by = "code"
            elif re.fullmatch(r"[Ll][0-9]{1,5}", q):
                by = "lf"
            elif has_tangut(q):
                by = "form"
            elif re.search(r"[\u4e00-\u9fff]", q):
                by = "zh"
            else:
                by = "en"

        if by == "code":
            return [self.card(from_codepoint(q))]
        if by == "form":
            forms = [q] if q in self.entries or q in self.parts or q in self.codes else []
        elif by == "lf":
            forms = self.lf.get("L" + q.upper().removeprefix("L").zfill(4), [])
        elif by == "gx":
            forms = self.pron.get(normalize_sound(q), [])
        elif by == "rime":
            if not self.rime:
                raise ValueError("Supply rime=*.dict.yaml to search by Rime code")
            forms = self.rime.get(q, [])
        elif by == "parts":
            if not self.parts:
                raise ValueError("Supply ids=TangutIDS.txt to search by IDS components")
            forms = [t for t, s in self.parts.items() if all(c in s for c in q)]
        elif by in self.reverse:
            val = normalize_key(q).translate(self.fold)
            forms = list(self.reverse[by].get(val, []))
            if len(set(forms)) < limit:
                for term, additional in self.reverse[by].items():
                    if val in term and (
                        by == "zh" or re.search(r"(?<!\w)" + re.escape(val) + r"(?!\w)", term)
                    ):
                        forms.extend(additional)
        else:
            raise ValueError(f"Unknown lookup index: {by!r}")

        return [self.card(t) for t in list(dict.fromkeys(forms))[:limit]]

    def homophones(self, query: str, limit: int = 50) -> list[dict[str, Any]]:
        """Find Tangut forms sharing the same normalized Gong Xun reconstruction."""
        q = query.strip()
        if not q or limit < 1:
            raise ValueError("Use a nonempty query and a positive limit")
        readings: list[str] = []
        if has_tangut(q):
            for entry in self.entries.get(q, []):
                if entry.get("gx"):
                    readings.append(normalize_sound(entry["gx"]))
        else:
            readings.append(normalize_sound(q))
        forms: list[str] = []
        for reading in dict.fromkeys(readings):
            forms.extend(self.pron.get(reading, []))
        return [self.card(t) for t in list(dict.fromkeys(forms))[:limit]]

    def search(self, query: str, limit: int = 20) -> list[dict[str, Any]]:
        return self.corpus_store.search(query, limit=limit)

    def syntax(self, form: str, limit: int = 10) -> list[dict[str, Any]]:
        return self.corpus_store.syntax(form, limit=limit)

    def concordance(self, text: str, limit: int = 5) -> list[dict[str, Any]]:
        return self.corpus_store.concordance(text, limit=limit)

    def conllu(self, passage_id: str | None = None) -> str:
        return self.corpus_store.conllu(passage_id)

    def stats(self) -> dict[str, Any]:
        return {
            **self.corpus_store.stats(),
            "lexicon_forms": len(self.entries),
            "li_fanwen_ids": len(self.lf),
            "gx_readings": len(self.pron),
        }

    def annotate(self, text: str, passage: str | None = None) -> dict[str, Any]:
        """Return gold MiCA annotations for an attested passage or DP dictionary segmentation."""
        if passage is None:
            matches = [k for k, p in self.corpus.items() if p["txg"] == text]
            passage = matches[0] if len(matches) == 1 else None
        if passage is not None:
            if passage not in self.corpus:
                raise KeyError(f"Unknown passage ID: {passage!r}")
            if self.corpus[passage]["txg"] != text:
                raise ValueError("Text differs from the original passage")

        def make_token(i: int, surface: str) -> dict[str, Any]:
            entries = self.entries.get(surface, [])
            return {
                "start": i,
                "end": i + len(surface),
                "text": surface,
                "entries": entries,
                "missing": (
                    not entries
                    and has_tangut(surface)
                    and any(c not in self.entries for c in surface if is_tangut_ideograph(c))
                ),
            }

        out: list[dict[str, Any]] = []
        if passage in self.gold:
            i = 0
            for form, lemma, pos, features, head, dep in self.gold[passage]:
                out.append(
                    {
                        **make_token(i, form),
                        "lemma": lemma,
                        "upos": pos,
                        "features": features,
                        "head": head,
                        "dep": dep,
                    }
                )
                i += len(form)
        else:
            n = len(text)
            cost = [(0, 0, 0)] * (n + 1)
            ends = [0] * n
            options: list[list[int]] = [[] for _ in range(n)]
            for i in range(n - 1, -1, -1):
                lengths = [
                    j
                    for j in range(i + 1, min(n, i + self.maxlen) + 1)
                    if text[i:j] in self.entries
                ]
                options[i] = lengths

                def weight(
                    j: int, _i: int = i, _lengths: list[int] = lengths
                ) -> tuple[int, int, int]:
                    a, b, c = cost[j]
                    return (
                        a + int(not _lengths and is_tangut_ideograph(text[_i])),
                        b + 1,
                        c - min(100, self.freq.get(text[_i:j], 0)),
                    )

                ends[i] = min(lengths or [i + 1], key=weight)
                cost[i] = weight(ends[i])

            i = 0
            while i < n:
                j = ends[i]
                out.append(
                    {
                        **make_token(i, text[i:j]),
                        "alternatives": [text[i:z] for z in options[i] if z != j],
                    }
                )
                i = j

        return {
            "text": text,
            "passage": passage,
            "method": "MiCA" if passage in self.gold else "dictionary",
            "tokens": out,
            "unknown": [t["start"] for t in out if t["missing"]],
        }

    def gloss(
        self,
        text: str,
        *,
        passage: str | None = None,
        lang: str = "en",
    ) -> dict[str, Any]:
        """Produce Leipzig-style interlinear gloss rows for ``text``."""
        if lang not in ("en", "zh"):
            raise ValueError("lang must be 'en' or 'zh'")
        ann = self.annotate(text, passage=passage)
        surfaces: list[str] = []
        readings: list[str] = []
        glosses: list[str] = []
        upos: list[str] = []

        for tok in ann["tokens"]:
            surface = tok["text"]
            surfaces.append(surface)
            gx = next((e["gx"] for e in tok["entries"] if e.get("gx")), "-")
            readings.append(gx)
            sense_list: list[str] = []
            for e in tok["entries"]:
                vals = e.get(lang) or []
                if vals:
                    sense_list.append(vals[0])
                    break
            if not sense_list:
                other = "zh" if lang == "en" else "en"
                for e in tok["entries"]:
                    vals = e.get(other) or []
                    if vals:
                        sense_list.append(vals[0])
                        break
            glosses.append(sense_list[0] if sense_list else ("?" if tok["missing"] else surface))
            upos.append(tok.get("upos") or "-")

        lines = [
            "  ".join(surfaces),
            "  ".join(readings),
            "  ".join(glosses),
        ]
        if any(p != "-" for p in upos):
            lines.append("  ".join(upos))
        return {
            "text": text,
            "passage": ann["passage"],
            "method": ann["method"],
            "tokens": surfaces,
            "readings": readings,
            "glosses": glosses,
            "upos": upos,
            "interlinear": "\n".join(lines),
        }

    def kwic(self, query: str, width: int = 10, whole: bool = False) -> list[dict[str, Any]]:
        """Key-word-in-context search across the 503 MiCA passages."""
        if width < 0 or not query:
            raise ValueError("Invalid query or window width")
        output: list[dict[str, Any]] = []
        for pid, p in self.corpus.items():
            text = p["txg"]
            if query not in text:
                continue
            tokens = self.annotate(text, pid)["tokens"]
            start = text.find(query)
            while start >= 0:
                end = start + len(query)
                aligned = [t for t in tokens if t["start"] < end and t["end"] > start]
                if not whole or (len(aligned) == 1 and aligned[0]["text"] == query):
                    output.append(
                        {
                            "id": pid,
                            "start": start,
                            "end": end,
                            "left": text[max(0, start - width) : start],
                            "match": query,
                            "right": text[end : end + width],
                            "zh": p["zh"],
                            "upos": [t.get("upos") for t in aligned],
                        }
                    )
                start = text.find(query, start + 1)
        return output


# Short alias
Reader = TangutReader
