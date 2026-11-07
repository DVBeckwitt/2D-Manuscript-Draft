#!/usr/bin/env python3
"""Build a dated, numbered manuscript response PDF using existing review markup.

The clean sources remain the source of truth. A review prefix selects this pass,
while public labels are ordinary numbers matching the source PDF annotations.
"""
from __future__ import annotations

import argparse
import importlib.util
import io
import json
from pathlib import Path
import re
import shutil
import subprocess
import sys
from xml.sax.saxutils import escape

from pypdf import PdfReader, PdfWriter
from pypdf.generic import NameObject, TextStringObject, ArrayObject
from reportlab.lib import colors
from reportlab.lib.styles import ParagraphStyle
from reportlab.pdfgen import canvas
from reportlab.platypus import Paragraph

ROOT = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location("advisor_review", ROOT / "scripts/build-advisor-review.py")
review = importlib.util.module_from_spec(spec)
sys.modules[spec.name] = review
spec.loader.exec_module(review)

MARGIN = 354.0
TOP, BOTTOM, GAP = 38.0, 30.0, 9.0
INK = colors.HexColor("#182734")
PALETTE = {"CHANGED": "#A11B32", "CLARIFIED": "#266B70", "KEPT": "#355E98", "OPEN": "#94650D", "CLOSED": "#266B70"}


def local_destination(reader, item):
    """Resolve a link in its source document before destination names collide."""
    action = item.get("/A", {})
    destination = item.get("/Dest")
    if destination is None and action.get("/S") == "/GoTo":
        destination = action.get("/D")
    if isinstance(destination, str):
        return reader.named_destinations[str(destination)].dest_array
    return destination


def navigation_signature(reader):
    page_refs = {p.indirect_reference.idnum: i for i,p in enumerate(reader.pages)}
    links = []
    for page_number,page in enumerate(reader.pages):
        for annotation_number,ref in enumerate(page.get("/Annots", [])):
            destination = local_destination(reader,ref.get_object())
            if destination is not None:
                target = page_refs[destination[0].idnum] if hasattr(destination[0],"idnum") else int(destination[0])
                links.append((page_number,annotation_number,target))
    outlines = []
    def walk(items):
        for item in items:
            if isinstance(item,list):
                walk(item)
            else:
                outlines.append((str(item.title),reader.get_destination_page_number(item)))
    walk(reader.outline)
    return links,outlines


def resolve_local_navigation(reader):
    """Use explicit page references for local links and imported bookmarks."""
    def resolve(item):
        destination = local_destination(reader,item)
        if destination is not None:
            if "/Dest" in item:
                item[NameObject("/Dest")] = ArrayObject(destination)
            else:
                item["/A"][NameObject("/D")] = ArrayObject(destination)
    for page in reader.pages:
        for ref in page.get("/Annots", []):
            resolve(ref.get_object())
    def walk(ref):
        while ref:
            item = ref.get_object()
            resolve(item)
            walk(item.get("/First"))
            ref = item.get("/Next")
    walk(reader.trailer["/Root"].get("/Outlines", {}).get("/First"))


def compile_document(document, work, prefix, exact_layout=False):
    cwd = ROOT if document == "main" else ROOT / "2D_Supplemental"
    entry = "main.tex" if document == "main" else "SI_failure_modes.tex"
    directory = work / document
    directory.mkdir(parents=True, exist_ok=True)
    job = document + "_numbered_review"
    wrapper = directory / (job + "_wrapper.tex")
    layout_mode = "\\def\\AdvisorReviewExactLayout{1}\n" if exact_layout else ""
    wrapper.write_text("\\def\\AdvisorReviewMode{1}\n\\def\\AdvisorReviewPrefix{" + prefix + "}\n" + layout_mode + "\\input{" + entry + "}\n", encoding="utf-8")
    executable = shutil.which("latexmk")
    if not executable:
        raise RuntimeError("The repository's latexmk executable is unavailable.")
    command = [executable, "-norc", "-bibtexfudge-", "-pdf", "-g", "-interaction=nonstopmode", "-halt-on-error", "-file-line-error", "-outdir=" + directory.as_posix(), "-jobname=" + job, wrapper.as_posix()]
    result = subprocess.run(command, cwd=cwd, capture_output=True, text=True, errors="replace")
    (directory / "build_console.log").write_text(result.stdout + result.stderr, encoding="utf-8")
    if result.returncode:
        raise RuntimeError(f"Review build failed: {directory / 'build_console.log'}")
    log = (directory / (job + ".log")).read_text(encoding="utf-8", errors="replace")
    problems = re.findall(r"[^\n]*(?:undefined references|Citation .* undefined|Reference .* undefined|Float too large|Overfull \\[hv]box|Missing character)[^\n]*", log)
    (directory / "build_checks.json").write_text(json.dumps({"command": command, "problems": problems}, indent=2), encoding="utf-8")
    if problems:
        raise RuntimeError(f"Unresolved review layout/reference problems: {problems}")
    return directory / (job + ".pdf")


def collect_source(path, order="annotation"):
    notes = {}
    for page_number, page in enumerate(PdfReader(path).pages, 1):
        page_notes = []
        for ref in page.get("/Annots", []):
            a = ref.get_object()
            if a.get("/Subtype") not in ("/Text", "/Highlight"):
                continue
            contents = str(a.get("/Contents", "")).strip()
            if not contents:
                continue
            rect = [float(value) for value in a.get("/Rect", [0, 0, 0, 0])]
            page_notes.append((max(rect[1], rect[3]), min(rect[0], rect[2]),
                               {"original": contents.replace("\r", " "), "source_page": page_number, "author": str(a.get("/T", ""))}))
        if order == "reading":
            page_notes.sort(key=lambda item: (-item[0], item[1]))
        for _, _, note in page_notes:
            notes[len(notes) + 1] = note
    return notes


def configure_annotations(prefix, entries, part, suppressed):
    def read_notes(page):
        gathered = {}
        for ref in page.get("/Annots", []):
            a = ref.get_object()
            identifier = str(a.get("/NM", ""))
            if a.get("/Subtype") != "/Text" or not identifier.startswith(prefix + "-"):
                continue
            match = re.match(re.escape(prefix) + r"-(\d+)", identifier)
            if not match:
                raise ValueError(f"Malformed comment anchor {identifier}")
            number = int(match.group(1))
            if number in suppressed:
                continue
            if number not in entries:
                raise ValueError(f"Unknown comment number {number}")
            y = max(float(a["/Rect"][1]), float(a["/Rect"][3]))
            if number not in gathered or y > gathered[number].anchor_y:
                gathered[number] = review.Note(f"{prefix}-{number:02}", entries[number]["response"], y)
        return sorted(gathered.values(), key=lambda note: -note.anchor_y)

    def overlay(width, height, notes, page_number):
        content_width = MARGIN - 42
        usable = height - TOP - BOTTOM
        for size in (9.5, 9.25, 9.0):
            style = ParagraphStyle("side", fontName=review.FONT, fontSize=size, leading=size * 1.25, textColor=INK, splitLongWords=True)
            for note in notes:
                number = int(note.identifier.split("-")[-1])
                entry = entries[number]
                color = PALETTE[entry["status"]]
                html = f'<font color="{color}"><b>{number} &nbsp; {entry["status"]}</b></font> <font color="#626B73">Original p. {entry["source_page"]}</font><br/>'
                html += '<font color="#525B63"><b>Comment:</b> ' + escape(entry["original"]) + '</font><br/>'
                html += '<b>Response:</b> ' + escape(entry["response"])
                if entry.get("evidence_page"):
                    html += '<br/><font color="#355E98"><u>Open review evidence</u></font>'
                note.paragraph = Paragraph(html, style)
                note.height = note.paragraph.wrap(content_width, height)[1] + 10
            required = sum(n.height for n in notes) + max(0, len(notes)-1)*GAP
            if required <= usable:
                break
        else:
            raise review.MarginOverflow(f"{part} p.{page_number}: side notes require {required:.1f}pt, {usable:.1f}pt available")
        floor = TOP
        for note in notes:
            note.top = max(floor, height - note.anchor_y - 8)
            floor = note.top + note.height + GAP
        ceiling = height - BOTTOM
        for note in reversed(notes):
            note.top = min(note.top, ceiling-note.height)
            ceiling = note.top-GAP
        # Several comments can share one TeX anchor. Separate their margin
        # badges while retaining the true passage location in the receipt.
        marker_positions = []
        ceiling = height-TOP
        for note in notes:
            marker_positions.append(min(ceiling, max(BOTTOM, note.anchor_y)))
            ceiling = marker_positions[-1]-20
        floor = BOTTOM
        for i in range(len(marker_positions)-1, -1, -1):
            marker_positions[i] = max(floor, marker_positions[i])
            floor = marker_positions[i]+20
        stream = io.BytesIO()
        c = canvas.Canvas(stream, pagesize=(width+MARGIN, height))
        c.setFillColor(colors.HexColor("#F6F8FA"))
        c.rect(width+3, 0, MARGIN-3, height, fill=1, stroke=0)
        records = []
        for i, note in enumerate(notes):
            number = int(note.identifier.split("-")[-1])
            entry = entries[number]
            if note.top < TOP-.01 or note.top+note.height > height-BOTTOM+.01:
                raise review.MarginOverflow("Side note outside page")
            if i and note.top < notes[i-1].top+notes[i-1].height+GAP-.01:
                raise review.MarginOverflow("Side notes overlap")
            x, y = width+21, height-note.top-note.height
            note.paragraph.drawOn(c, x, y+5)
            color = colors.HexColor(PALETTE[entry["status"]])
            anchor = marker_positions[i]
            if i and marker_positions[i-1]-anchor < 20-.01:
                raise review.MarginOverflow("Numbered passage markers overlap")
            card_y = height-note.top-5
            c.setStrokeColor(color)
            c.setLineWidth(.55)
            c.line(width-8, anchor, width+6, anchor)
            c.line(width+6, anchor, width+16, card_y)
            c.setFillColor(colors.white)
            c.circle(width-18, anchor, 8.5, fill=1, stroke=1)
            c.setFillColor(color)
            c.setFont(review.BOLD, 8)
            c.drawCentredString(width-18, anchor-2.8, str(number))
            records.append({"id": note.identifier, "number": number, "status": entry["status"], "anchor_y": anchor, "source_anchor_y": note.anchor_y, "bbox": [x,y,x+content_width,height-note.top], "font_pt": size, "within_margin": True, "marker_nonoverlap": True})
        c.save()
        stream.seek(0)
        return PdfReader(stream).pages[0], records

    review.read_notes = read_notes
    review.page_overlay = overlay
    review.MARGIN_WIDTH = MARGIN


def cover(entries, destinations, size, has_evidence=False, original_attached=True,
          review_date="October 21, 2026"):
    stream = io.BytesIO()
    c = canvas.Canvas(stream, pagesize=size)
    w,h=size
    c.setFillColor(INK)
    c.setFont(review.BOLD, 22)
    c.drawString(38,h-52,"Manuscript changes and responses")
    c.setFont(review.FONT, 11)
    c.drawString(38,h-74,f"{review_date} annotations | {len(entries)} comments")
    style = ParagraphStyle("cover", fontName=review.FONT,fontSize=10.5,leading=14,textColor=INK)
    explanation = "Red passages show this revision. Red frames identify revised or new figures. Numbered markers point to printed side notes containing the original comment and the response."
    if any(e["status"] == "OPEN" for e in entries.values()):
        explanation += " OPEN means that the intended correction still needs clarification."
    if original_attached:
        explanation += " The original annotated PDF is embedded as an attachment."
    if has_evidence:
        evidence_numbers = ", ".join(str(n) for n,e in entries.items() if e.get("evidence_page"))
        explanation += f" Links in notes {evidence_numbers} open the review evidence after the SI. The reference structure CIF is also attached."
    intro = Paragraph(explanation,style)
    ph=intro.wrap(w-76,100)[1];intro.drawOn(c,38,h-96-ph)
    top=h-120-ph
    c.setFont(review.BOLD,10)
    c.drawString(38,top,"NOTE")
    c.drawString(83,top,"DECISION / SUBJECT")
    c.drawString(w-144,top,"REVIEW PAGE")
    links=[]
    row=16.8
    for i,(number,e) in enumerate(entries.items(),1):
        y=top-i*row
        c.setFillColor(colors.HexColor(PALETTE[e["status"]]))
        c.setFont(review.BOLD,9)
        c.drawString(38,y,str(number))
        c.drawString(83,y,e["status"])
        c.setFillColor(INK);c.setFont(review.FONT,9)
        c.drawString(163,y,e["title"])
        dest=destinations[number]
        c.drawString(w-144,y,dest["label"])
        links.append((number,(30,y-3,w-35,y+11)))
    c.setFillColor(colors.HexColor("#667480"));c.setFont(review.FONT,8.5)
    c.drawString(38,25,"Main manuscript followed by Supporting Information. Click a row or use PDF bookmarks to jump to a note.")
    c.save();stream.seek(0)
    return PdfReader(stream),links


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source-comments",type=Path,required=True)
    parser.add_argument("--responses",type=Path,required=True)
    parser.add_argument("--prefix",default="PFM21")
    parser.add_argument("--comment-order",choices=("annotation","reading"),default="annotation",help="Number source comments in stored annotation order or top-to-bottom page order")
    parser.add_argument("--review-date",default="October 21, 2026",help="Date of the source annotations for the index and PDF metadata")
    parser.add_argument("--exact-layout",action="store_true",help="Preserve clean figure dimensions and avoid paragraph-changing annotation anchors")
    parser.add_argument("--work-dir",type=Path,required=True)
    parser.add_argument("--output",type=Path,required=True)
    parser.add_argument("--skip-build",action="store_true")
    parser.add_argument("--include-index",action="store_true",help="Prepend the optional comment-location index")
    parser.add_argument("--evidence-pdf",type=Path)
    parser.add_argument("--attachment",type=Path,action="append",default=[])
    args=parser.parse_args()
    work=args.work_dir.resolve();work.mkdir(parents=True,exist_ok=True)
    source=collect_source(args.source_comments,args.comment_order)
    decisions=json.loads(args.responses.read_text(encoding="utf-8"))
    entries={int(n):{**source[int(n)],**e} for n,e in decisions.items()}
    if set(entries)!=set(source):raise ValueError("Responses do not cover every source annotation")
    suppressed = {n for n,e in entries.items() if e["status"].upper() == "CLOSED"}
    entries = {n:e for n,e in entries.items() if n not in suppressed}
    if not args.evidence_pdf:
        for entry in entries.values():
            entry.pop("evidence_page", None)
    front_count = int(args.include_index)
    reports=[];parts=[];destinations={};offset=front_count
    for doc,title in [("main","Main"),("si","SI")]:
        pdf=work/doc/(doc+"_numbered_review.pdf") if args.skip_build else compile_document(doc,work,args.prefix,args.exact_layout)
        configure_annotations(args.prefix,entries,title,suppressed)
        marked=work/(doc+"_with_responses.pdf")
        report=review.annotate_pdf(pdf,marked,work/(doc+"_verification.json"))
        reports.append(report);parts.append(marked)
        for p in report["pages"]:
            for n in p["notes"]:
                destinations.setdefault(n["number"],{"page":offset+p["page"]-1,"label":f"{title} {p['page']}"})
        offset+=report["page_count"]
    if set(destinations)!=set(entries):raise ValueError("Every comment must have a live manuscript/SI anchor")
    evidence_count = len(PdfReader(args.evidence_pdf).pages) if args.evidence_pdf else 0
    for e in entries.values():
        if e.get("evidence_page") and not 1 <= e["evidence_page"] <= evidence_count:
            raise ValueError("Response evidence page is unavailable")
    writer=PdfWriter();links=[]
    if args.include_index:
        first=PdfReader(parts[0]).pages[0]
        front,links=cover(entries,destinations,(float(first.mediabox.width),float(first.mediabox.height)),bool(evidence_count),not suppressed,args.review_date)
        writer.append(front)
    expected_links = []
    expected_outlines = []
    removed_annotations = 0
    part_offset = front_count
    for path in parts:
        part = PdfReader(path)
        # Omitted notes must also disappear from the viewer's comments panel.
        for page in part.pages:
            kept = []
            for ref in page.get("/Annots", []):
                name = str(ref.get_object().get("/NM", ""))
                match = re.match(re.escape(args.prefix) + r"-(\d+)", name)
                if match and int(match.group(1)) in suppressed:
                    removed_annotations += 1
                else:
                    kept.append(ref)
            if "/Annots" in page:
                page[NameObject("/Annots")] = ArrayObject(kept)
        local_links,local_outlines = navigation_signature(part)
        expected_links.extend((p+part_offset,a,d+part_offset) for p,a,d in local_links)
        expected_outlines.extend((title,d+part_offset) for title,d in local_outlines)
        resolve_local_navigation(part)
        writer.append(part)
        part_offset += len(part.pages)
    if args.evidence_pdf:
        writer.append(args.evidence_pdf)
    from pypdf.annotations import Link
    for number,rect in links:
        writer.add_annotation(0,Link(rect=rect,target_page_index=destinations[number]["page"]))
    writer.add_outline_item("Main manuscript",front_count)
    writer.add_outline_item("Supporting Information",front_count+reports[0]["page_count"])
    for n,e in entries.items():writer.add_outline_item(f"{n}. {e['title']} [{e['status']}]",destinations[n]["page"])
    evidence_links = []
    part_offset = front_count
    for report in reports:
        for p in report["pages"]:
            for n in p["notes"]:
                evidence_page = entries[n["number"]].get("evidence_page")
                if evidence_page:
                    target = offset+evidence_page-1
                    writer.add_annotation(part_offset+p["page"]-1,Link(rect=n["bbox"],target_page_index=target))
                    evidence_links.append({"number":n["number"],"from_page":part_offset+p["page"],"to_page":target+1})
        part_offset += report["page_count"]
    if evidence_count:
        writer.add_outline_item("Review evidence",offset)
        for n,e in entries.items():
            if e.get("evidence_page"):
                writer.add_outline_item(f"{n}. Supporting review evidence",offset+e["evidence_page"]-1)
    # Public annotation identities are plain numbers, as requested.
    for page in writer.pages:
        for ref in page.get("/Annots",[]):
            a=ref.get_object();name=str(a.get("/NM",""))
            if name.startswith(args.prefix+"-"):
                number=int(re.match(re.escape(args.prefix)+r"-(\d+)",name).group(1));e=entries[number]
                a[NameObject("/NM")]=TextStringObject(str(number))
                a[NameObject("/T")]=TextStringObject("Response "+str(number))
                a[NameObject("/Contents")]=TextStringObject(str(number)+". "+e["status"]+": "+e["response"])
    # The unchanged original stays on disk. Do not reintroduce omitted comments
    # through an embedded copy of that annotated source.
    if not suppressed:
        writer.add_attachment(args.source_comments.name,args.source_comments.read_bytes())
    for path in args.attachment:
        writer.add_attachment(path.name,path.read_bytes())
    writer.add_metadata({"/Title":f"Manuscript changes and responses - {args.review_date}","/Author":"Manuscript review","/Subject":f"{len(entries)} numbered comments, changes, retained choices and unresolved questions"})
    args.output.parent.mkdir(parents=True,exist_ok=True);writer.write(args.output)
    check=PdfReader(args.output)
    assert len(check.pages)==offset+evidence_count
    actual_links,actual_outlines = navigation_signature(check)
    actual_link_map = {(p,a):d for p,a,d in actual_links}
    assert all(actual_link_map[(p,a)] == d for p,a,d in expected_links)
    assert actual_outlines[:len(expected_outlines)] == expected_outlines
    for path in args.attachment:
        assert check.attachments[path.name][0] == path.read_bytes()
    public_text = "\n".join(p.extract_text() or "" for p in check.pages)
    assert args.prefix not in public_text
    compact = lambda text: re.sub(r"\s+", "", text)
    missing_comments = [n for n,e in entries.items() if compact(e["original"]) not in compact(public_text)]
    assert not missing_comments, f"Original comment text missing: {missing_comments}"
    for page in check.pages:
        for ref in page.get("/Annots", []):
            a = ref.get_object()
            assert str(a.get("/NM", "")) not in {str(n) for n in suppressed}
            assert not re.search(r"\bCLOSED\b", str(a.get("/Contents", "")))
    assert not re.search(r"\bCLOSED\b", public_text)
    assert not any(re.match(rf"{n}\. ", title) for n in suppressed for title,_ in actual_outlines)
    if not evidence_count:
        assert "Open review evidence" not in public_text
        assert not any("review evidence" in title.lower() for title,_ in actual_outlines)
    report={"status":"PASS","output":str(args.output.resolve()),"page_count":len(check.pages),"comments":len(entries),"visible_labels":list(entries),"minimum_note_font_pt":min(r["minimum_note_font_pt"] for r in reports),"all_visible_source_comment_text_included":True,"suppressed_closed_comments":sorted(suppressed),"removed_closed_annotations":removed_annotations,"original_pdf_embedded":args.source_comments.name in check.attachments,"destinations":destinations,"parts":[{"pages":r["page_count"],"links_preserved":r["links_before"]==r["links_after"],"text_preserved":r["all_original_page_text_preserved"]} for r in reports]}
    assert report["original_pdf_embedded"] == (not suppressed)
    if not suppressed:
        assert check.attachments[args.source_comments.name][0] == args.source_comments.read_bytes()
    report.update({"index_pages":front_count,"evidence_pages":evidence_count,"evidence_links":evidence_links,"verified_attachments":[p.name for p in args.attachment],"verified_original_link_targets":len(expected_links),"verified_imported_bookmark_targets":len(expected_outlines),"source_comment_order":args.comment_order,"review_date":args.review_date,"exact_layout":args.exact_layout})
    (work/"combined_verification.json").write_text(json.dumps(report,indent=2),encoding="utf-8")
    print(json.dumps(report,indent=2))


if __name__=="__main__":
    main()
