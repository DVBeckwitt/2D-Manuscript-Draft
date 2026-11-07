#!/usr/bin/env python3
"""Build isolated review PDFs and print their embedded revision notes in a margin.

The manuscript sources decide what is red. This script never infers scientific
changes, recolors figures, or alters the source page layout. Its margin overlays
are added outside each original page and preserve links and PDF annotations.
"""
from __future__ import annotations

import argparse
from collections import Counter
from dataclasses import dataclass
from datetime import datetime, timezone
import hashlib
import io
import json
from pathlib import Path
import re
import shutil
import subprocess
import sys
from xml.sax.saxutils import escape

from pypdf import PdfReader, PdfWriter
from pypdf.generic import NameObject, NumberObject, RectangleObject
from reportlab.lib import colors
from reportlab.lib.styles import ParagraphStyle
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.pdfgen import canvas
from reportlab.platypus import Paragraph

ROOT = Path(__file__).resolve().parents[1]
BUILD = ROOT / "output/advisor_revision_20260929/review_build"
OUTPUT = ROOT / "output/pdf"
RED = colors.Color(172 / 255, 24 / 255, 36 / 255)
MARGIN_WIDTH = 225.0
NOTE_LEFT = 18.0
NOTE_RIGHT = 15.0
PAGE_TOP = 38.0
PAGE_BOTTOM = 34.0
NOTE_GAP = 10.0
LEGEND = (
    "<b>How to read this review</b><br/>"
    "Red text marks changed or new passages, at passage level rather than as a "
    "word-by-word diff. A red frame marks a new or revised figure; scientific "
    "colors are retained.<br/><br/>"
    "Margin notes explain the revision and identify comments in the original "
    "advisor PDF (PFM29) or times in the meeting recording. Figure and equation "
    "numbers follow this revised document.<br/><br/>"
    "An unresolved scientific check is identified explicitly; a clearer "
    "explanation does not by itself verify a model claim."
)


@dataclass
class Note:
    identifier: str
    rationale: str
    anchor_y: float
    occurrence: int = 0
    paragraph: Paragraph | None = None
    height: float = 0.0
    top: float = 0.0


class MarginOverflow(RuntimeError):
    pass


def sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def register_fonts() -> tuple[str, str]:
    candidates = [
        (Path("C:/Windows/Fonts/arial.ttf"), Path("C:/Windows/Fonts/arialbd.ttf")),
        (Path("/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"),
         Path("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf")),
    ]
    for regular, bold in candidates:
        if regular.is_file() and bold.is_file():
            pdfmetrics.registerFont(TTFont("ReviewSans", str(regular)))
            pdfmetrics.registerFont(TTFont("ReviewSansBold", str(bold)))
            pdfmetrics.registerFontFamily(
                "ReviewSans", normal="ReviewSans", bold="ReviewSansBold",
                italic="ReviewSans", boldItalic="ReviewSansBold")
            return "ReviewSans", "ReviewSansBold"
    return "Helvetica", "Helvetica-Bold"


FONT, BOLD = register_fonts()


def plain_rationale(text: str) -> str:
    # pdfTeX detokenize may emit a space after a control sequence. Do not attempt
    # to interpret TeX commands as executable markup. Escape the text below.
    return re.sub(r"\s+", " ", text).strip()


def read_notes(page) -> list[Note]:
    notes = []
    for item in page.get("/Annots", []):
        annotation = item.get_object()
        if annotation.get("/Subtype") != "/Text":
            continue
        if str(annotation.get("/T", "")) != "Advisor revision":
            continue
        contents = plain_rationale(str(annotation.get("/Contents", "")))
        identifier = str(annotation.get("/NM", "")).strip()
        if not identifier or not contents:
            raise ValueError("Revision annotation has no ID or rationale.")
        prefix = identifier + ":"
        rationale = contents[len(prefix):].strip() if contents.startswith(prefix) else contents
        rect = [float(x) for x in annotation["/Rect"]]
        notes.append(Note(identifier, rationale, max(rect[1], rect[3])))
    return sorted(notes, key=lambda n: -n.anchor_y)


def count_links(page) -> int:
    return sum(item.get_object().get("/Subtype") == "/Link"
               for item in page.get("/Annots", []))


def count_outlines(outline) -> int:
    return sum(count_outlines(item) if isinstance(item, list) else 1 for item in outline)


def red_operations(page) -> int:
    content = page.get_contents()
    if content is None:
        return 0
    n = 0
    for args, operator in content.operations:
        if operator in (b"rg", b"RG") and len(args) == 3:
            target = (172 / 255, 24 / 255, 36 / 255)
            if all(abs(float(a) - b) < .005 for a, b in zip(args, target)):
                n += 1
    return n


def style(size: float) -> ParagraphStyle:
    return ParagraphStyle(
        "review", fontName=FONT, fontSize=size, leading=size * 1.22,
        textColor=RED, spaceBefore=0, spaceAfter=0,
        splitLongWords=True, allowWidows=0, allowOrphans=0,
    )


def layout_notes(notes: list[Note], page_height: float, first_page: bool):
    width = MARGIN_WIDTH - NOTE_LEFT - NOTE_RIGHT
    legend = Paragraph(LEGEND, style(8.5)) if first_page else None
    legend_height = legend.wrap(width, page_height)[1] if legend else 0
    available_top = PAGE_TOP + (legend_height + 22 if legend else 0)
    available_bottom = page_height - PAGE_BOTTOM
    size_used = 8.5
    for size in (8.5, 8.25, 8.0):
        size_used = size
        for note in notes:
            note.paragraph = Paragraph(
                "<b>" + escape(note.identifier) + "</b><br/>" + escape(note.rationale),
                style(size))
            note.height = note.paragraph.wrap(width, page_height)[1] + 8
        required = sum(n.height for n in notes) + max(0, len(notes) - 1) * NOTE_GAP
        if required <= available_bottom - available_top:
            break
    else:
        raise MarginOverflow(
            f"Notes need {required:.1f} pt at 8 pt; "
            f"{available_bottom-available_top:.1f} pt available. "
            f"IDs: {', '.join(n.identifier for n in notes)}")

    # Keep the order of anchors. Forward packing follows the original lines;
    # a backward pass moves crowded late notes upward without clipping.
    floor = available_top
    for note in notes:
        ideal_top = page_height - note.anchor_y - 5
        note.top = max(floor, ideal_top)
        floor = note.top + note.height + NOTE_GAP
    ceiling = available_bottom
    for note in reversed(notes):
        note.top = min(note.top, ceiling - note.height)
        ceiling = note.top - NOTE_GAP
    for index, note in enumerate(notes):
        if note.top < available_top - .01 or note.top + note.height > available_bottom + .01:
            raise MarginOverflow("Internal placement check failed.")
        if index and note.top < notes[index - 1].top + notes[index - 1].height + NOTE_GAP - .01:
            raise MarginOverflow("Two margin notes overlap.")
    return legend, legend_height, size_used


def page_overlay(width: float, height: float, notes: list[Note], page_number: int):
    legend, legend_height, size = layout_notes(notes, height, page_number == 1)
    stream = io.BytesIO()
    c = canvas.Canvas(stream, pagesize=(width + MARGIN_WIDTH, height))
    c.setStrokeColor(colors.Color(.87, .82, .82))
    c.setLineWidth(.5)
    c.line(width + 7, PAGE_BOTTOM - 8, width + 7, height - 20)
    c.setFillColor(RED)
    c.setFont(BOLD, 8)
    c.drawString(width + NOTE_LEFT, height - 22, "ADVISOR REVISION | page " + str(page_number))
    if legend:
        legend.drawOn(c, width + NOTE_LEFT, height - PAGE_TOP - legend_height)
    records = []
    for note in notes:
        x = width + NOTE_LEFT
        bottom = height - note.top - note.height
        note.paragraph.drawOn(c, x, bottom + 4)
        note_center = height - note.top - 5
        anchor = min(max(note.anchor_y, PAGE_BOTTOM - 4), height - 28)
        # Leader stays in the outer page margin and the newly added strip.
        c.setStrokeColor(RED)
        c.setLineWidth(.55)
        c.line(width - 16, anchor, width + 3, anchor)
        c.line(width + 3, anchor, width + NOTE_LEFT - 5, note_center)
        c.circle(width - 16, anchor, 1.25, stroke=1, fill=0)
        records.append({
            "id": note.identifier,
            "occurrence": note.occurrence,
            "rationale": note.rationale,
            "anchor_y": note.anchor_y,
            "bbox": [x, bottom, width + MARGIN_WIDTH - NOTE_RIGHT, height - note.top],
            "font_pt": size,
            "within_margin": x >= width and bottom >= PAGE_BOTTOM - .01,
        })
    c.save()
    stream.seek(0)
    return PdfReader(stream).pages[0], records


def normalize_text(text: str) -> str:
    return re.sub(r"\s+", "", text)


def annotate_pdf(source: Path, destination: Path, report_path: Path) -> dict:
    source = source.resolve()
    destination.parent.mkdir(parents=True, exist_ok=True)
    report_path.parent.mkdir(parents=True, exist_ok=True)
    reader = PdfReader(source)
    writer = PdfWriter(clone_from=reader)
    original_text = []
    original_links = []
    original_annotations = []
    source_red = []
    placed_pages = []
    identifiers = Counter()
    try:
        for i, page in enumerate(writer.pages):
            if int(page.get("/Rotate", 0)) % 360:
                raise ValueError("Review pipeline requires unrotated manuscript pages.")
            box = page.mediabox
            if abs(float(box.left)) > .01 or abs(float(box.bottom)) > .01:
                raise ValueError("Review pipeline requires zero-origin manuscript pages.")
            width, height = float(box.width), float(box.height)
            original_text.append(normalize_text(reader.pages[i].extract_text() or ""))
            original_links.append(count_links(reader.pages[i]))
            original_annotations.append(len(reader.pages[i].get("/Annots", [])))
            source_red.append(red_operations(reader.pages[i]))
            notes = read_notes(page)
            # The printed margin replaces viewer-specific sticky-note icons.
            # Retain the actual annotation objects and text for PDF readers.
            for item in page.get("/Annots", []):
                annotation = item.get_object()
                if annotation.get("/Subtype") == "/Text" and str(annotation.get("/T", "")) == "Advisor revision":
                    annotation[NameObject("/F")] = NumberObject(2)  # Hidden
            for note in notes:
                identifiers[note.identifier] += 1
                note.occurrence = identifiers[note.identifier]
            overlay, records = page_overlay(width, height, notes, i + 1)
            page.mediabox = RectangleObject([0, 0, width + MARGIN_WIDTH, height])
            page.cropbox = RectangleObject([0, 0, width + MARGIN_WIDTH, height])
            page.trimbox = RectangleObject([0, 0, width + MARGIN_WIDTH, height])
            page.merge_page(overlay, over=True)
            placed_pages.append({
                "page": i + 1,
                "original_size": [width, height],
                "review_size": [width + MARGIN_WIDTH, height],
                "notes": records,
                "source_red_operators": source_red[-1],
            })
        if not identifiers:
            raise ValueError("No advisor revision annotations found; refusing an unmarked review.")
        writer.add_metadata({
            "/Title": "Advisor revision with red changes and printed margin comments",
            "/Subject": "Passage-level revision markup; original advisor PDF and meeting references",
            "/Creator": "build-advisor-review.py",
            "/Keywords": "advisor review, red changes, margin comments, PFM29",
        })
        temporary = destination.with_suffix(".pending.pdf")
        writer.write(temporary)
        check = PdfReader(temporary)
        errors = []
        if len(check.pages) != len(reader.pages):
            errors.append("page count changed")
        after_annotations = []
        after_links = []
        for i, page in enumerate(check.pages):
            after_annotations.append(len(page.get("/Annots", [])))
            after_links.append(count_links(page))
            if original_text[i] not in normalize_text(page.extract_text() or ""):
                errors.append(f"original page text not preserved on page {i+1}")
            if original_annotations[i] != after_annotations[-1]:
                errors.append(f"annotation count changed on page {i+1}")
            if original_links[i] != after_links[-1]:
                errors.append(f"link count changed on page {i+1}")
        if len(reader.named_destinations) != len(check.named_destinations):
            errors.append("named destination count changed")
        if count_outlines(reader.outline) != count_outlines(check.outline):
            errors.append("outline count changed")
        report = {
            "created_utc": datetime.now(timezone.utc).isoformat(),
            "status": "PASS" if not errors else "FAIL",
            "source": str(source),
            "output": str(destination),
            "source_sha256": sha256(source),
            "page_count": len(check.pages),
            "note_count": sum(identifiers.values()),
            "unique_note_labels": len(identifiers),
            "repeated_labels": {k: v for k, v in identifiers.items() if v > 1},
            "minimum_note_font_pt": min(n["font_pt"] for p in placed_pages for n in p["notes"]),
            "margin_overflow_count": 0,
            "viewer_note_icons_hidden": True,
            "source_red_operator_count": sum(source_red),
            "all_original_page_text_preserved": not any("text not preserved" in e for e in errors),
            "links_before": sum(original_links), "links_after": sum(after_links),
            "annotations_before": sum(original_annotations),
            "annotations_after": sum(after_annotations),
            "named_destinations_before": len(reader.named_destinations),
            "named_destinations_after": len(check.named_destinations),
            "outline_items_before": count_outlines(reader.outline),
            "outline_items_after": count_outlines(check.outline),
            "errors": errors, "pages": placed_pages,
        }
        if errors:
            report["pending_output"] = str(temporary)
        else:
            temporary.replace(destination)
            report["output_sha256"] = sha256(destination)
        report_path.write_text(json.dumps(report, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
        if errors:
            raise RuntimeError("PDF verification failed: " + "; ".join(errors))
        return report
    except MarginOverflow as exc:
        failure = {"status": "FAIL", "source": str(source),
                   "reason": "margin overflow", "details": str(exc),
                   "completed_pages": len(placed_pages)}
        report_path.write_text(json.dumps(failure, indent=2) + "\n", encoding="utf-8")
        raise


def compile_review(document: str) -> tuple[Path, Path]:
    if document == "main":
        cwd, entry, job = ROOT, "main.tex", "main_advisor_review"
    else:
        cwd, entry, job = ROOT / "2D_Supplemental", "SI_failure_modes.tex", "si_advisor_review"
    outdir = BUILD / document
    outdir.mkdir(parents=True, exist_ok=True)
    wrapper = outdir / (job + "_wrapper.tex")
    wrapper.write_text(
        "% Generated review wrapper; canonical sources are read without modification.\n"
        "\\def\\AdvisorReviewMode{1}\n\\input{" + entry + "}\n", encoding="utf-8")
    latexmk = shutil.which("latexmk")
    if not latexmk:
        raise RuntimeError("latexmk is required.")
    command = [
        latexmk, "-norc", "-bibtexfudge-", "-pdf", "-g",
        "-interaction=nonstopmode", "-halt-on-error", "-file-line-error",
        "-outdir=" + outdir.as_posix(), "-jobname=" + job, wrapper.as_posix(),
    ]
    result = subprocess.run(command, cwd=cwd, capture_output=True, text=True, errors="replace")
    log = outdir / "build_console.log"
    log.write_text(result.stdout + "\n" + result.stderr, encoding="utf-8")
    if result.returncode:
        raise RuntimeError(f"{document} review compilation failed ({result.returncode}); see {log}")
    pdf = outdir / (job + ".pdf")
    if not pdf.is_file():
        raise RuntimeError(f"latexmk produced no PDF: {pdf}")
    texlog = (outdir / (job + ".log")).read_text(encoding="utf-8", errors="replace")
    warnings = {
        "undefined_references": bool(re.search(r"(undefined references|Citation .* undefined|Reference .* undefined)", texlog)),
        "overfull_boxes": re.findall(r"Overfull \\[hv]box[^\n]*", texlog),
        "oversized_floats": re.findall(r"Float too large[^\n]*", texlog),
    }
    (outdir / "build_checks.json").write_text(
        json.dumps({"command": command, "cwd": str(cwd), **warnings}, indent=2) + "\n",
        encoding="utf-8")
    if warnings["undefined_references"] or warnings["oversized_floats"]:
        raise RuntimeError(f"{document} has unresolved references or oversized floats; see {outdir / 'build_checks.json'}")
    return pdf, outdir


def self_test() -> dict:
    fixture = BUILD / "self_test"
    fixture.mkdir(parents=True, exist_ok=True)
    tex = fixture / "fixture.tex"
    source = r"""\documentclass[12pt]{article}
\usepackage{xcolor}
\usepackage[colorlinks=true]{hyperref}
\def\AdvisorReviewMode{1}
\input{MACROS}
\begin{document}
\section{Fixture heading}\label{sec:fixture}
Original black text remains in this page. See \href{https://example.com}{link}.
\begin{reviewchange}{PFM29-TEST-01}{Explains the equation before it is used.}
This changed paragraph is red. The reference points to Section~\ref{sec:fixture}.
\[
I(Q)=|F(Q)|^2.
\]
\end{reviewchange}
\begin{reviewchange}{PFM29-TEST-02}{Defines the measure and preserves normalization.}
A second red paragraph verifies close note anchors and ordering.
\end{reviewchange}
\reviewfigure{PFM29-TEST-03}{Adds the missing diagram while preserving its colors.}{
{\color{blue}\rule{180pt}{30pt}}}
\newpage
\section{Second page}
Original text is preserved here as well.
\begin{reviewchange}{PFM29-TEST-04}{Meeting 00:50:00: introduces the orientation construction.}
This second-page revision validates multi-page annotation extraction.
\end{reviewchange}
\end{document}
"""
    tex.write_text(source.replace("MACROS", (ROOT / "advisor_review_macros.tex").as_posix()), encoding="utf-8")
    exe = shutil.which("pdflatex")
    if not exe:
        raise RuntimeError("pdflatex is required for the self-test.")
    for _ in range(2):
        result = subprocess.run([exe, "-interaction=nonstopmode", "-halt-on-error",
                                 "-output-directory=" + fixture.as_posix(), tex.as_posix()],
                                cwd=ROOT, capture_output=True, text=True, errors="replace")
        (fixture / "fixture_console.log").write_text(result.stdout + result.stderr, encoding="utf-8")
        if result.returncode:
            raise RuntimeError("Fixture compilation failed; see fixture_console.log")
    report = annotate_pdf(fixture / "fixture.pdf", fixture / "fixture_review.pdf",
                          fixture / "verification.json")
    if report["note_count"] != 4 or report["page_count"] != 2:
        raise AssertionError("Fixture expected four notes on two pages.")
    if report["source_red_operator_count"] < 4:
        raise AssertionError("Fixture red source operators missing.")
    try:
        crowded = [Note(f"CROWDED-{i}", "A deliberately long rationale " * 15, 700-i) for i in range(30)]
        layout_notes(crowded, 792, False)
    except MarginOverflow:
        report["overflow_rejection_test"] = "PASS"
    else:
        raise AssertionError("Overflow fixture should fail.")
    (fixture / "verification.json").write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    return report


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--document", choices=("main", "si", "both"), default="both")
    parser.add_argument("--self-test", action="store_true", help="Only run the technical two-page fixture.")
    parser.add_argument("--postprocess", type=Path, help="Skip compilation and annotate this already-built PDF.")
    parser.add_argument("--output", type=Path, help="Output for --postprocess.")
    parser.add_argument("--report", type=Path, help="Verification JSON for --postprocess.")
    args = parser.parse_args()
    if args.self_test:
        reports = [self_test()]
    elif args.postprocess:
        if not args.output or not args.report:
            parser.error("--postprocess requires --output and --report")
        reports = [annotate_pdf(args.postprocess, args.output, args.report)]
    else:
        reports = []
        for doc in (("main", "si") if args.document == "both" else (args.document,)):
            pdf, outdir = compile_review(doc)
            name = "20260929_Advisor_Revision_Red.pdf" if doc == "main" else "20260929_Advisor_Revision_SI_Red.pdf"
            reports.append(annotate_pdf(pdf, OUTPUT / name, outdir / "verification.json"))
    print(json.dumps([{k: r[k] for k in
                       ("status", "output", "page_count", "note_count", "minimum_note_font_pt",
                        "links_before", "links_after", "source_red_operator_count")}
                      for r in reports], indent=2))


if __name__ == "__main__":
    try:
        main()
    except Exception as error:
        print(f"ERROR: {error}", file=sys.stderr)
        raise SystemExit(1)
