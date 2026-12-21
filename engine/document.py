"""Utilitas dokumen: style teks, build PDF, gabung PDF, format tanggal."""
import re
from pathlib import Path
from xml.sax.saxutils import escape

from reportlab.lib.enums import TA_JUSTIFY, TA_LEFT, TA_RIGHT
from reportlab.lib.styles import ParagraphStyle
from reportlab.lib.units import cm
from reportlab.platypus import Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle

from .kop import MARGIN_B, MARGIN_L, MARGIN_R, MARGIN_T, PAGE_H, PAGE_W, first_page, later_page

BULAN = [
    "Januari", "Februari", "Maret", "April", "Mei", "Juni",
    "Juli", "Agustus", "September", "Oktober", "November", "Desember",
]


def format_tanggal(value):
    """YYYY-MM-DD -> '12 Oktober 2025'; teks lain dikembalikan apa adanya."""
    m = re.fullmatch(r"(\d{4})-(\d{2})-(\d{2})", str(value).strip())
    if not m:
        return str(value)
    tahun, bulan, hari = m.groups()
    return f"{int(hari)} {BULAN[int(bulan) - 1]} {tahun}"


def slug(value):
    return re.sub(r"[^A-Za-z0-9._-]+", "-", value).strip("-") or "dokumen"


def make_styles():
    body = ParagraphStyle(
        "body", fontName="Helvetica", fontSize=11, leading=16,
        alignment=TA_JUSTIFY, spaceAfter=10,
    )
    plain = ParagraphStyle("plain", parent=body, alignment=TA_LEFT, spaceAfter=0)
    right = ParagraphStyle("right", parent=plain, alignment=TA_RIGHT)
    sig = ParagraphStyle("sig", parent=plain, leading=15)
    sig_bold = ParagraphStyle("sig_bold", parent=sig, fontName="Helvetica-Bold")
    small = ParagraphStyle("small", fontName="Helvetica", fontSize=9, leading=12)
    return {
        "body": body, "plain": plain, "right": right,
        "sig": sig, "sig_bold": sig_bold, "small": small,
    }


def build_pdf(dest, cfg, flowables, headline="", header_right="", title="", cover_first=False):
    """Tulis satu dokumen PDF: kop di halaman 1, header ringkas di halaman lanjutan.

    cover_first=True: halaman 1 polos (tanpa kop & nomor halaman), untuk cover
    dokumen seperti AD/ART; halaman berikutnya tetap ber-header ringkas.
    """
    doc = SimpleDocTemplate(
        str(dest),
        pagesize=(PAGE_W, PAGE_H),
        leftMargin=MARGIN_L,
        rightMargin=MARGIN_R,
        topMargin=MARGIN_T,
        bottomMargin=MARGIN_B,
        title=title or headline or cfg["nama"],
        author=cfg["nama"],
    )
    doc.ctx = {"cfg": cfg, "headline": headline, "header_right": header_right}
    first = (lambda c, d: None) if cover_first else first_page
    doc.build(flowables, onFirstPage=first, onLaterPages=later_page)


def signature_block(ttd, st, avail, space=1.9 * cm, width=6.5 * cm):
    """Blok tanda tangan rata kanan selebar `width`; nama kosong -> garis titik."""
    parts = [Paragraph(escape(ttd["jabatan"]), st["sig"]), Spacer(1, space)]
    if ttd.get("nama"):
        parts.append(Paragraph(f"<u>{escape(ttd['nama'])}</u>", st["sig_bold"]))
    else:
        parts.append(Paragraph("(" + "." * 34 + ")", st["sig"]))
    if ttd.get("nip"):
        parts.append(Paragraph(escape(ttd["nip"]), st["sig"]))
    return Table(
        [["", parts]],
        colWidths=[avail - width, width],
        style=TableStyle([
            ("VALIGN", (0, 0), (-1, -1), "TOP"),
            ("LEFTPADDING", (0, 0), (-1, -1), 0),
            ("RIGHTPADDING", (0, 0), (-1, -1), 0),
            ("TOPPADDING", (0, 0), (-1, -1), 0),
            ("BOTTOMPADDING", (0, 0), (-1, -1), 0),
        ]),
    )


def merge_pdfs(paths, dest):
    from pypdf import PdfWriter

    writer = PdfWriter()
    for path in paths:
        writer.append(str(path))
    with open(dest, "wb") as f:
        writer.write(f)
    return Path(dest)


def ensure_unique(paths):
    """Cegah dua dokumen menulis ke berkas yang sama (data hilang)."""
    seen = set()
    for path in paths:
        if path in seen:
            raise ValueError(f"nama berkas duplikat: {path.name}")
        seen.add(path)
