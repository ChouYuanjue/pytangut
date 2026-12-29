"""UD Tangut-MiCA parallel corpus, KWIC, CoNLL-U, syntax patterns, and n-gram concordance."""

from __future__ import annotations

import gzip
import json
import math
from collections import Counter, defaultdict
from pathlib import Path
from typing import Any

from .script import extract_tangut_runs, normalize_key

DATA_DIR = Path(__file__).resolve().parent / "data"


def read_json_asset(path: Path) -> Any:
    """Read a UTF-8 JSON or gzipped JSON asset."""
    opener = gzip.open if path.suffix == ".gz" else open
    with opener(path, "rt", encoding="utf-8-sig") as handle:
        return json.load(handle)


def _ngram_set(text: str, min_n: int = 2, max_n: int = 6) -> set[str]:
    grams: set[str] = set()
    for run in extract_tangut_runs(text):
        length = len(run)
        for n in range(min_n, min(max_n, length) + 1):
            for i in range(length - n + 1):
                grams.add(run[i : i + n])
    return grams


class TangutCorpus:
    """Bundled UD Tangut-MiCA parallel corpus and syntactic evidence index."""

    def __init__(self, data_dir: Path | None = None) -> None:
        base = data_dir or DATA_DIR
        self.gold: dict[str, list[list[Any]]] = read_json_asset(base / "mica.gz")
        self.fold: dict[int, str] = str.maketrans(read_json_asset(base / "search-fold.json"))
        syntax_blob = read_json_asset(base / "mica-syntax.json")
        self.syntax_revision: str = syntax_blob.get("revision", "")
        self.syntax_forms: dict[str, list[list[Any]]] = syntax_blob.get("forms", {})

        en_readings: dict[str, str] = read_json_asset(base / "english-readings.json")
        modern_readings: dict[str, list[str]] = read_json_asset(base / "readings.json")
        self.passages: dict[str, dict[str, Any]] = {}
        self.token_freq: Counter[str] = Counter()
        self._postings: dict[str, list[str]] = defaultdict(list)

        for p in read_json_asset(base / "passages.json"):
            pid = p["id"]
            record = {
                **p,
                "en": en_readings.get(pid, ""),
                "modern": modern_readings.get(pid, []),
            }
            self.passages[pid] = record
            for tok in self.gold.get(pid, []):
                self.token_freq[tok[0]] += 1
            for gram in _ngram_set(p["txg"]):
                self._postings[gram].append(pid)

    def search(self, query: str, limit: int = 20) -> list[dict[str, Any]]:
        """Search parallel passages by passage ID, Tangut, Chinese, or English substring."""
        if not query.strip() or limit < 1:
            raise ValueError("Invalid query or limit")
        if query in self.passages:
            return [self.passages[query]]
        folded = normalize_key(query).translate(self.fold)
        results: list[dict[str, Any]] = []
        for p in self.passages.values():
            fields = [p["txg"], p["zh"], p["en"], *p["modern"]]
            if any(folded in normalize_key(s).translate(self.fold) for s in fields):
                results.append(p)
                if len(results) >= limit:
                    break
        return results

    def syntax(self, form: str, limit: int = 10) -> list[dict[str, Any]]:
        """Return attested UD morphosyntactic patterns for a Tangut form."""
        raw = self.syntax_forms.get(form, [])[:limit]
        out: list[dict[str, Any]] = []
        for pattern, count in raw:
            parts = pattern.split(":")
            item: dict[str, Any] = {
                "pattern": pattern,
                "count": count,
                "upos": parts[0] if len(parts) > 0 else "",
                "deprel": parts[1] if len(parts) > 1 else "",
            }
            if len(parts) >= 4:
                item["head_upos"] = parts[2]
                item["position"] = parts[3]
            if len(parts) >= 5:
                item["feats"] = ":".join(parts[4:])
            out.append(item)
        return out

    def concordance(self, text: str, limit: int = 5) -> list[dict[str, Any]]:
        """Retrieve manuscript contexts sharing IDF-weighted Tangut n-grams with ``text``."""
        if not text.strip() or limit < 1:
            raise ValueError("Invalid query or limit")
        total = len(self.passages)
        max_df = total * 0.35
        hits: dict[str, list[tuple[str, float]]] = defaultdict(list)
        for gram in _ngram_set(text):
            ids = self._postings.get(gram)
            if not ids or len(ids) > max_df:
                continue
            weight = math.log(1.0 + total / len(ids)) * math.sqrt(len(gram) - 1)
            for pid in ids:
                hits[pid].append((gram, weight))

        ranked: list[tuple[float, str, list[tuple[str, float]]]] = []
        for pid, grams in hits.items():
            picked: list[tuple[str, float]] = []
            for gram, weight in sorted(grams, key=lambda x: (-x[1], -len(x[0]), x[0])):
                if not any(gram in prev or prev in gram for prev, _ in picked):
                    picked.append((gram, weight))
            ranked.append((sum(w for _, w in picked), pid, picked))
        ranked.sort(key=lambda x: (-x[0], x[1]))

        selected: list[dict[str, Any]] = []
        covered: set[str] = set()
        pool = list(ranked)
        while len(selected) < limit and pool:
            best_idx = 0
            best_val = -1.0
            for idx, (_score, _pid, picked) in enumerate(pool):
                val = sum(w * (0.2 if g in covered else 1.0) for g, w in picked)
                if val > best_val:
                    best_val = val
                    best_idx = idx
            _score, pid, picked = pool.pop(best_idx)
            if selected and all(g in covered for g, _ in picked):
                break
            covered.update(g for g, _ in picked)
            p = self.passages[pid]
            entry: dict[str, Any] = {
                "id": pid,
                "score": round(best_val, 4),
                "shared": [g for g, _ in picked[:5]],
                "txg": p["txg"],
                "zh": p["zh"],
            }
            if p["en"]:
                entry["en"] = p["en"]
            selected.append(entry)
        return selected

    def conllu(self, passage_id: str | None = None) -> str:
        """Export one passage or the full gold treebank in CoNLL-U format."""
        keys = [passage_id] if passage_id is not None else list(self.gold.keys())
        blocks: list[str] = []
        for key in keys:
            if key not in self.gold:
                raise KeyError(f"Unknown gold passage ID: {key!r}")
            lines = [f"# sent_id = {key}", f"# text = {self.passages[key]['txg']}"]
            for i, (form, lemma, pos, features, head, dep) in enumerate(self.gold[key], 1):
                lines.append(
                    "\t".join(map(str, [i, form, lemma, pos, "_", features, head, dep, "_", "_"]))
                )
            blocks.append("\n".join(lines) + "\n")
        return "\n".join(blocks)

    def stats(self) -> dict[str, Any]:
        """Return summary statistics of the bundled Tangut-MiCA corpus."""
        upos_counts: Counter[str] = Counter()
        total_tokens = 0
        for toks in self.gold.values():
            total_tokens += len(toks)
            for tok in toks:
                upos_counts[tok[2]] += 1
        return {
            "passages": len(self.passages),
            "gold_sentences": len(self.gold),
            "tokens": total_tokens,
            "unique_forms": len(self.token_freq),
            "syntax_forms": len(self.syntax_forms),
            "upos_distribution": dict(upos_counts.most_common()),
        }
