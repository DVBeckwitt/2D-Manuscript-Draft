from argparse import ArgumentParser
from io import BytesIO
from pathlib import Path

from pypdf import PdfReader, PdfWriter
from pypdf.annotations import Link
from pypdf.generic import Fit, NameObject, TextStringObject
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.pdfmetrics import stringWidth
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.pdfgen import canvas


def namespace_destinations(reader):
    def mark_action(node):
        if "/A" in node and node["/A"].get("/S") == "/GoTo":
            action = node["/A"]
            dest = action["/D"]
            assert isinstance(dest, str)
            action[NameObject("/D")] = TextStringObject("si." + dest)

    def namespace_names(tree):
        for entry in tree.get("/Kids", []):
            namespace_names(entry.get_object())
        for key in ("/Limits", "/Names"):
            if key in tree:
                entries = tree[key]
                step = 2 if key == "/Names" else 1
                for index in range(0, len(entries), step):
                    entries[index] = TextStringObject("si." + entries[index])

    def namespace_outline(item):
        mark_action(item)
        for pointer in ("/First", "/Next"):
            if pointer in item:
                namespace_outline(item[pointer])

    namespace_names(reader.root_object["/Names"]["/Dests"])
    namespace_outline(reader.root_object["/Outlines"])
    for page in reader.pages:
        for annotation in page.get("/Annots", []):
            mark_action(annotation.get_object())


def overlay(writer, page_index, article_pages, second=False):
    blue = "#164f7a"
    ink = "#223b4e"
    muted = "#35495a"
    stream = BytesIO()
    c = canvas.Canvas(
        stream, pagesize=(612, 792), invariant=1, initialFontName="ReviewRoman"
    )

    def label(x, y, text, size, color):
        c.setFillColor(color)
        c.setFont("ReviewRoman", size)
        c.drawCentredString(x, y, text)

    def target(x, y, text, size):
        label(x, y, text, size, blue)
        width = stringWidth(text, "ReviewRoman", size)
        c.setStrokeColor(blue)
        c.setLineWidth(0.42)
        c.line(x - width / 2, y - 2.4, x + width / 2, y - 2.4)
        return (x - width / 2 - 5, y - 6, x + width / 2 + 5, y + size + 3)

    if second:
        label(306, 703, "Part II", 12, ink)
        rect = target(306, 581, "Return to Part I. Manuscript", 11)
    else:
        manuscript = "Part I. Manuscript"
        supporting = "Part II. Supporting Information"
        size = 12
        manuscript_width, supporting_width = (
            stringWidth(text, "ReviewRoman", size) for text in (manuscript, supporting)
        )
        left = 306 - (manuscript_width + supporting_width + 28) / 2
        label(left + manuscript_width / 2, 574, manuscript, size, ink)
        label(left + manuscript_width + 14, 574, "\u00b7", size, muted)
        rect = target(
            left + manuscript_width + 28 + supporting_width / 2, 574, supporting, size
        )
        label(
            306,
            553.5,
            "I\u2019ve included these temporary links for our internal review.",
            11,
            muted,
        )

    c.showPage()
    c.save()
    writer.pages[page_index].merge_page(PdfReader(stream).pages[0])
    annotation = Link(
        rect=rect,
        target_page_index=0 if second else article_pages,
        fit=Fit.xyz(left=0, top=792, zoom=None),
    )
    annotation[NameObject("/Contents")] = TextStringObject(
        "Return to Part I. Manuscript"
        if second
        else "Go to Part II. Supporting Information"
    )
    writer.add_annotation(page_number=page_index, annotation=annotation)


def assemble(article_path, supplement_path, output_path):
    article = PdfReader(article_path)
    supplement = PdfReader(supplement_path)
    article_pages = len(article.pages)
    assert len(supplement.pages) == 39
    assert "In this preview" in article.pages[-1].extract_text(), (
        "Expected the disclosure on the final manuscript page"
    )
    assert all(
        tuple(page.mediabox) == (0, 0, 612, 792)
        for page in (article.pages[0], supplement.pages[0])
    )
    pdfmetrics.registerFont(TTFont("ReviewRoman", "C:/Windows/Fonts/times.ttf"))
    writer = PdfWriter()
    namespace_destinations(supplement)
    writer.append(article, outline_item="Part I. Manuscript")
    writer.append(supplement, outline_item="Part II. Supporting Information")
    overlay(writer, 0, article_pages)
    overlay(writer, article_pages, article_pages, second=True)
    writer.add_metadata(
        {
            "/Title": article.metadata.title.replace(
                "(beta manuscript)", "(beta manuscript and supporting information)"
            ),
            "/Subject": f"Temporary draft for internal use only. See page {article_pages} for the note on synthetic and empirical curves.",
        }
    )
    writer.page_mode = "/UseNone"
    writer.write(output_path)
    result = PdfReader(output_path)
    assert len(result.pages) == article_pages + 39
    print(
        f"{len(result.pages)} pages, {len(result.named_destinations)} named destinations. Part II starts on PDF page {article_pages + 1}."
    )


def main():
    parser = ArgumentParser()
    parser.add_argument("article", type=Path, help="Local beta manuscript PDF (Part I)")
    parser.add_argument(
        "supplement", type=Path, help="Published 39-page supplement PDF"
    )
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    assemble(args.article, args.supplement, args.output)


if __name__ == "__main__":
    main()
