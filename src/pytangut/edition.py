"""Philological batch annotation, TSV collation round-trip, and offline HTML sheet."""

from __future__ import annotations

import base64
import csv
import hashlib
import json
from collections.abc import Iterator
from contextlib import ExitStack
from html import escape
from pathlib import Path
from typing import Any

from .lexicon import TangutReader

REVIEW_FIELDS = ["id", "sha256", "text", "gloss", "revision", "note"]


def iter_lines(path: str | Path) -> Iterator[tuple[str, str, dict[str, Any]]]:
    """Yield ``(record_id, text, metadata)`` from plain-text or OCR JSONL files."""
    file_path = Path(path)
    is_jsonl = file_path.suffix.lower() == ".jsonl"
    with file_path.open("r", encoding="utf-8-sig") as handle:
        for i, raw_line in enumerate(handle, 1):
            if not raw_line.strip():
                continue
            record = json.loads(raw_line) if is_jsonl else {"text": raw_line.rstrip("\r\n")}
            prefix = str(record.get("id", i))
            if "lines" in record:
                page_info = {k: v for k, v in record.items() if k != "lines"}
                for j, part in enumerate(record["lines"], 1):
                    line_obj = {"text": part} if isinstance(part, str) else part
                    yield f"{prefix}/{j}", line_obj["text"], {
                        "page_info": page_info,
                        "line": line_obj,
                    }
            else:
                yield prefix, record["text"], record


def run_batch(
    path: str | Path,
    *,
    reader: TangutReader | None = None,
    review_tsv: str | Path | None = None,
    edits_tsv: str | Path | None = None,
    lang: str = "en",
) -> list[dict[str, Any]]:
    """Annotate a TXT/JSONL document batch, optionally writing review TSV or merging edits."""
    edits: dict[str, dict[str, str]] = {}
    if edits_tsv is not None:
        with Path(edits_tsv).open("r", encoding="utf-8-sig", newline="") as handle:
            rows = csv.DictReader(handle, delimiter="\t")
            if rows.fieldnames != REVIEW_FIELDS:
                raise ValueError(f"Expected review TSV header {REVIEW_FIELDS}")
            for row in rows:
                if row["id"] in edits:
                    raise ValueError(f"Duplicate edit ID: {row['id']}")
                edits[row["id"]] = row

    tasks: dict[str, tuple[str, dict[str, Any], str]] = {}
    for rec_id, text, meta in iter_lines(path):
        if not rec_id or rec_id in tasks:
            raise ValueError(f"Empty or duplicate ID: {rec_id!r}")
        digest = hashlib.sha256(text.encode("utf-8")).hexdigest()
        if rec_id in edits and (edits[rec_id]["sha256"] != digest or edits[rec_id]["text"] != text):
            raise ValueError(f"Stale edit for ID {rec_id!r}: source text changed")
        tasks[rec_id] = (text, meta, digest)

    unknown_edits = set(edits) - set(tasks)
    if unknown_edits:
        raise ValueError(f"Unknown edit IDs: {sorted(unknown_edits)}")

    active_reader = reader or TangutReader()
    results: list[dict[str, Any]] = []

    with ExitStack() as stack:
        writer = None
        if review_tsv is not None:
            handle = stack.enter_context(
                Path(review_tsv).open("x", encoding="utf-8-sig", newline="")
            )
            writer = csv.DictWriter(handle, REVIEW_FIELDS, delimiter="\t")
            writer.writeheader()

        for rec_id, (text, meta, digest) in tasks.items():
            annotation = active_reader.annotate(text)
            gloss_info = active_reader.gloss(text, passage=annotation["passage"], lang=lang)
            gloss_line = " ".join(gloss_info["glosses"])
            rev = edits.get(rec_id, {})
            record = {
                "id": rec_id,
                "sha256": digest,
                "text": text,
                "gloss": gloss_line,
                "revision": rev.get("revision", ""),
                "note": rev.get("note", ""),
            }
            if writer is not None:
                writer.writerow(record)
            results.append(
                {
                    **record,
                    "original": meta,
                    "final": record["revision"] or gloss_line,
                    "annotation": annotation,
                    "concordance": active_reader.concordance(text, limit=3),
                }
            )
    return results


def write_reading_sheet(
    output_path: str | Path,
    results_path: str | Path,
    *,
    font_path: str | Path | None = None,
) -> Path:
    """Generate a lightweight, network-free HTML collation sheet from batch JSONL output.

    Uses installed system Tangut fonts by default (e.g. Noto Serif Tangut) to keep the
    package slim; optionally embeds a user-supplied local ``.woff2`` or ``.ttf`` font.
    """
    font_css = ""
    if font_path is not None:
        fp = Path(font_path)
        mime = "font/woff2" if fp.suffix.lower() == ".woff2" else "font/ttf"
        encoded = base64.b64encode(fp.read_bytes()).decode("ascii")
        font_css = f"@font-face{{font-family:PyTangutUser;src:url(data:{mime};base64,{encoded})}}"

    css = (
        font_css
        + "body{margin:auto;max-width:960px;padding:24px;color:#292733;background:#f7f5ee;"
        "font:16px/1.6 system-ui,'Noto Serif Tangut',PyTangutUser,serif}"
        "header{position:sticky;top:0;background:#f7f5ee;padding:12px 0;"
        "border-bottom:2px solid #272537;z-index:2}"
        "button{float:right;color:white;background:#3f4068;padding:10px 20px;"
        "border:none;border-radius:6px;cursor:pointer}"
        "section{padding:22px 0;border-bottom:1px solid #ccc}"
        "summary{cursor:pointer;font:27px 'Noto Serif Tangut',PyTangutUser,serif}"
        "details{background:white;border:1px solid #ddd;padding:8px;max-width:100%;"
        "overflow-wrap:anywhere}"
        "article{display:flex;gap:4px;flex-wrap:wrap;align-items:flex-start}"
        "small{color:#725849}"
        "textarea{display:block;font:16px/1.6 system-ui,'Noto Serif Tangut',PyTangutUser,serif;"
        "width:96%;border:1px solid #ccc;padding:6px;margin:5px 0}"
        "p{white-space:pre-wrap}.miss{border-color:#bc5a25}"
    )

    def esc(val: Any) -> str:
        return escape(str(val))

    out_file = Path(output_path)
    with (
        out_file.open("x", encoding="utf-8") as f,
        Path(results_path).open("r", encoding="utf-8-sig") as g,
    ):
        def w(line: str) -> None:
            print(line, file=f)

        w(
            f'<!doctype html><meta charset="utf-8"><title>pytangut · Collation Sheet</title>'
            f'<style>{css}</style><header><button onclick="save()">Export edits.tsv</button>'
            "<strong>PYTANGUT · Collation Sheet</strong> — Click tokens to inspect glosses"
            "</header>"
        )
        for line in g:
            if not line.strip():
                continue
            r = json.loads(line)
            ann = r["annotation"]
            w(
                f"<section><small>{esc(r['id'])} · {esc(ann['method'])} · "
                f"{esc(ann.get('passage') or '')}</small><p>{esc(r['text'])}</p><article>"
            )
            for tok in ann["tokens"]:
                cls = "miss" if tok["missing"] else ""
                w(
                    f'<details class="{cls}"><summary>{esc(tok["text"])}</summary>'
                    f"{tok['start']}–{tok['end']} {esc(tok.get('upos', ''))} "
                    f"{esc(tok.get('dep', ''))} {esc(tok.get('head', ''))}"
                )
                for d in tok["entries"]:
                    parts = [
                        d.get("lf"),
                        d.get("gx"),
                        ", ".join(d.get("zh", [])),
                        ", ".join(d.get("en", [])),
                        d.get("source"),
                    ]
                    w("<div>" + esc(" · ".join(p for p in parts if p)) + "</div>")
                if tok.get("alternatives"):
                    w("<div>Alternatives: " + esc(" / ".join(tok["alternatives"])) + "</div>")
                w("</details>")
            payload = esc(json.dumps([r[k] for k in ("id", "sha256", "text", "gloss")]))
            w(
                f'</article><p>Gloss: {esc(r["gloss"])}</p><div data-row="{payload}">'
                f'<textarea placeholder="Revision">{esc(r.get("revision", ""))}</textarea>'
                f'<textarea placeholder="Philological note">{esc(r.get("note", ""))}</textarea>'
                f"</div></section>"
            )
        w(
            r"""<script>function save(){
let rows=['id\tsha256\ttext\tgloss\trevision\tnote'];
for(let d of document.querySelectorAll('[data-row]')){
let r=JSON.parse(d.dataset.row).concat([...d.querySelectorAll('textarea')].map(t=>t.value));
rows.push(r.map(v=>'"'+v.replaceAll('"','""')+'"').join('\t'))}
let blob=new Blob(['\ufeff'+rows.join('\r\n')],{type:'text/tab-separated-values'});
let a=document.createElement('a');
a.href=URL.createObjectURL(blob);
a.download='edits.tsv';a.click()}</script>"""
        )
    return out_file
