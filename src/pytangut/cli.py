"""Command-line interface for pytangut."""

from __future__ import annotations

import argparse
import contextlib
import json
import sys
from collections.abc import Sequence
from typing import Any

from . import __version__
from .edition import run_batch, write_reading_sheet
from .lexicon import TangutReader
from .numerals import parse_numeral
from .phonology import SUPPORTED_SYSTEMS, analyze_phonology


def _configure_stdio() -> None:
    if hasattr(sys.stdout, "reconfigure"):
        with contextlib.suppress(Exception):
            sys.stdout.reconfigure(encoding="utf-8")


def _emit(obj: Any, pretty: bool = False) -> None:
    indent = 2 if pretty else None
    print(json.dumps(obj, ensure_ascii=False, allow_nan=False, indent=indent))


def _add_lexicon_args(parser: argparse.ArgumentParser) -> None:
    parser.add_argument("--ids", help="Path to TangutIDS.txt for component lookup.")
    parser.add_argument("--dictionary", help="Path to custom JSON dictionary.")
    parser.add_argument("--rime", help="Path to plain-text Rime *.dict.yaml file.")


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="pytangut",
        description="Pure-Python computational linguistics and philology toolkit for Tangut.",
    )
    parser.add_argument("--version", action="version", version=f"%(prog)s {__version__}")
    parser.add_argument("--pretty", action="store_true", help="Pretty-print JSON output.")
    sub = parser.add_subparsers(dest="cmd", required=True)

    p_lookup = sub.add_parser("lookup", help="Look up Tangut characters/words across indices.")
    p_lookup.add_argument("query", help="Tangut form, U+codepoint, Lxxxx, GX reading, zh, or en.")
    p_lookup.add_argument(
        "--by",
        default="auto",
        choices=["auto", "code", "gx", "lf", "form", "zh", "en", "parts", "rime"],
    )
    p_lookup.add_argument("--limit", type=int, default=20)
    _add_lexicon_args(p_lookup)

    p_homo = sub.add_parser("homophones", help="List forms sharing a normalized GX reconstruction.")
    p_homo.add_argument("query", help="Tangut form or Gong Xun reading.")
    p_homo.add_argument("--limit", type=int, default=50)

    p_search = sub.add_parser("search", help="Search parallel UD Tangut-MiCA passages.")
    p_search.add_argument("query", help="Passage ID or Tangut/Chinese/English substring.")
    p_search.add_argument("--limit", type=int, default=20)

    p_kwic = sub.add_parser("kwic", help="Key-word-in-context search over MiCA passages.")
    p_kwic.add_argument("query", help="Tangut substring or token.")
    p_kwic.add_argument("--width", type=int, default=10)
    p_kwic.add_argument("--whole", action="store_true", help="Match whole gold tokens only.")

    p_conc = sub.add_parser("concordance", help="IDF-weighted n-gram manuscript concordance.")
    p_conc.add_argument("text", help="Tangut query line.")
    p_conc.add_argument("--limit", type=int, default=5)

    p_ann = sub.add_parser("annotate", help="Gold MiCA alignment or DP dictionary segmentation.")
    p_ann.add_argument("text", help="Tangut text.")
    p_ann.add_argument("--passage", help="Explicit MiCA passage ID.")
    _add_lexicon_args(p_ann)

    p_gloss = sub.add_parser("gloss", help="Produce Leipzig-style interlinear glossing.")
    p_gloss.add_argument("text", help="Tangut text.")
    p_gloss.add_argument("--passage", help="Explicit MiCA passage ID.")
    p_gloss.add_argument("--lang", default="en", choices=["en", "zh"])
    p_gloss.add_argument("--plain", action="store_true", help="Print plain interlinear text.")
    _add_lexicon_args(p_gloss)

    p_syn = sub.add_parser("syntax", help="Inspect attested UD morphosyntactic patterns.")
    p_syn.add_argument("form", help="Tangut word form.")
    p_syn.add_argument("--limit", type=int, default=10)

    p_num = sub.add_parser("numeral", help="Parse and convert Tangut/Chinese/English numerals.")
    p_num.add_argument("value", help="Cardinal numeral (1–9999) in Tangut, zh, en, or digits.")

    p_phon = sub.add_parser("phonology", help="Parse syllable via optional TgtOrtho adapter.")
    p_phon.add_argument("text", help="Phonological syllable string.")
    p_phon.add_argument("--system", default="GX202411", choices=list(SUPPORTED_SYSTEMS))

    p_conllu = sub.add_parser("conllu", help="Export MiCA treebank in CoNLL-U format.")
    p_conllu.add_argument("passage", nargs="?", help="Optional passage ID (defaults to all).")

    sub.add_parser("stats", help="Print bundled lexicon and corpus statistics.")

    p_batch = sub.add_parser("batch", help="Batch-annotate TXT/JSONL files with TSV collation.")
    p_batch.add_argument("file", help="Input .txt or .jsonl file.")
    p_batch.add_argument("--review", help="Write review TSV to this new file path.")
    p_batch.add_argument("--edits", help="Merge revised TSV edits from this file.")
    p_batch.add_argument("--lang", default="en", choices=["en", "zh"])
    _add_lexicon_args(p_batch)

    p_sheet = sub.add_parser(
        "sheet", help="Generate offline HTML collation sheet from batch JSONL."
    )
    p_sheet.add_argument("results", help="Input batch JSONL file.")
    p_sheet.add_argument("output", help="Output HTML file path (must not already exist).")
    p_sheet.add_argument("--font", help="Optional local .woff2/.ttf Tangut font to embed.")

    return parser


def main(argv: Sequence[str] | None = None) -> int:
    _configure_stdio()
    parser = build_parser()
    args = parser.parse_args(argv)
    try:
        if args.cmd == "numeral":
            parsed = parse_numeral(args.value)
            if parsed is None:
                raise ValueError(f"Unrecognized cardinal numeral: {args.value!r}")
            _emit(parsed, args.pretty)
        elif args.cmd == "phonology":
            _emit(analyze_phonology(args.text, args.system), args.pretty)
        elif args.cmd == "sheet":
            write_reading_sheet(args.output, args.results, font_path=args.font)
        elif args.cmd == "batch":
            reader = TangutReader(ids=args.ids, dictionary=args.dictionary, rime=args.rime)
            for rec in run_batch(
                args.file,
                reader=reader,
                review_tsv=args.review,
                edits_tsv=args.edits,
                lang=args.lang,
            ):
                _emit(rec, pretty=False)
        elif args.cmd == "conllu":
            print(TangutReader().conllu(args.passage), end="")
        elif args.cmd == "stats":
            _emit(TangutReader().stats(), args.pretty)
        elif args.cmd == "search":
            _emit(TangutReader().search(args.query, args.limit), args.pretty)
        elif args.cmd == "kwic":
            _emit(TangutReader().kwic(args.query, args.width, args.whole), args.pretty)
        elif args.cmd == "concordance":
            _emit(TangutReader().concordance(args.text, args.limit), args.pretty)
        elif args.cmd == "syntax":
            _emit(TangutReader().syntax(args.form, args.limit), args.pretty)
        elif args.cmd == "homophones":
            _emit(TangutReader().homophones(args.query, args.limit), args.pretty)
        elif args.cmd in ("lookup", "annotate", "gloss"):
            reader = TangutReader(ids=args.ids, dictionary=args.dictionary, rime=args.rime)
            if args.cmd == "lookup":
                _emit(reader.lookup(args.query, args.by, args.limit), args.pretty)
            elif args.cmd == "annotate":
                _emit(reader.annotate(args.text, args.passage), args.pretty)
            else:
                res = reader.gloss(args.text, passage=args.passage, lang=args.lang)
                if args.plain:
                    print(res["interlinear"])
                else:
                    _emit(res, args.pretty)
    except (ValueError, RuntimeError, OSError, KeyError, TypeError) as exc:
        parser.error(str(exc))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
