#!/usr/bin/env python3
"""Anggaran Dasar dan Anggaran Rumah Tangga perkumpulan.

Pemakaian: python data/ad-art/generate.py [--config ...] [--data ...] [--out ...]
"""
import json
import sys
from pathlib import Path
from xml.sax.saxutils import escape

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))

from reportlab.lib import colors
from reportlab.lib.enums import TA_CENTER
from reportlab.lib.styles import ParagraphStyle
from reportlab.lib.units import cm
from reportlab.lib.utils import ImageReader
from reportlab.pdfbase.pdfmetrics import stringWidth
from reportlab.platypus import Image, KeepTogether, PageBreak, Paragraph, Spacer
from reportlab.platypus.flowables import HRFlowable

from engine import (
    MARGIN_L,
    MARGIN_R,
    PAGE_W,
    build_pdf,
    ensure_unique,
    load_config,
    make_styles,
    merge_pdfs,
    parse_args,
    signature_block,
    slug,
)

BASE = Path(__file__).resolve().parent
ANGKA_ROMA = [
    (1000, "M"), (900, "CM"), (500, "D"), (400, "CD"), (100, "C"), (90, "XC"),
    (50, "L"), (40, "XL"), (10, "X"), (9, "IX"), (5, "V"), (4, "IV"), (1, "I"),
]


def angka_romawi(n):
    out = []
    for nilai, simbol in ANGKA_ROMA:
        while n >= nilai:
            out.append(simbol)
            n -= nilai
    return "".join(out)


def doc_styles(st):
    center = ParagraphStyle("center", parent=st["plain"], alignment=TA_CENTER)
    return {
        "title": ParagraphStyle("title", parent=center, fontName="Helvetica-Bold", fontSize=20, leading=26),
        "cover_kicker": ParagraphStyle("cover_kicker", parent=center, fontSize=9.5, leading=12),
        "cover_nama": ParagraphStyle("cover_nama", parent=center, fontName="Helvetica-Bold",
                                     fontSize=15, leading=19),
        "cover_title": ParagraphStyle("cover_title", parent=center, fontName="Helvetica-Bold",
                                      fontSize=24, leading=30),
        "cover_tahun": ParagraphStyle("cover_tahun", parent=center, fontName="Helvetica-Bold",
                                      fontSize=12, leading=16),
        "cover_slogan": ParagraphStyle("cover_slogan", parent=center, fontName="Helvetica-Oblique",
                                       fontSize=9.5, leading=13, textColor=colors.HexColor("#555555")),
        "cover_meta": ParagraphStyle("cover_meta", parent=center, fontSize=11, leading=16),
        "bab": ParagraphStyle("bab", parent=center, fontName="Helvetica-Bold", fontSize=11.5,
                              leading=16, spaceBefore=16, spaceAfter=2, keepWithNext=1),
        "bab_judul": ParagraphStyle("bab_judul", parent=center, fontName="Helvetica-Bold",
                                    fontSize=11.5, leading=15, spaceAfter=10, keepWithNext=1),
        "pasal": ParagraphStyle("pasal", parent=center, fontName="Helvetica-Bold", fontSize=11,
                                leading=15, spaceBefore=8, spaceAfter=1, keepWithNext=1),
        "pasal_judul": ParagraphStyle("pasal_judul", parent=center, fontName="Helvetica-Oblique",
                                      fontSize=10, leading=13, spaceAfter=5, keepWithNext=1),
        "ayat": ParagraphStyle("ayat", parent=st["body"], fontSize=10.5, leading=15.5,
                               spaceAfter=4),
        "mukadimah": ParagraphStyle("mukadimah", parent=st["body"], fontSize=10.5, leading=16),
        "center": center,
    }


def ayat_style(base, label):
    """Hanging indent selebar label '(n) ' agar baris lanjutan sejajar teks ayat."""
    indent = stringWidth(label, "Helvetica", 10.5)
    return ParagraphStyle(
        "ayat", parent=base, leftIndent=indent, firstLineIndent=-indent,
    )


def validate(item, idx):
    where = f"dokumen #{idx + 1}"
    for key in ("jenis", "nomor", "tahun", "mukadimah", "bab", "penutup", "ttd"):
        if not item.get(key):
            raise ValueError(f"{where}: field '{key}' wajib diisi")
    for key in ("mukadimah", "penutup"):
        if not all(isinstance(p, str) and p for p in item[key]):
            raise ValueError(f"{where}: '{key}' harus daftar paragraf teks")
    for bi, bab in enumerate(item["bab"], 1):
        if not bab.get("judul") or not bab.get("pasal"):
            raise ValueError(f"{where}: bab #{bi} harus punya 'judul' dan 'pasal'")
        for pi, pasal in enumerate(bab["pasal"], 1):
            ayat = pasal.get("ayat")
            if not isinstance(ayat, list) or not ayat or not all(isinstance(a, str) and a for a in ayat):
                raise ValueError(f"{where}: bab #{bi} pasal #{pi} harus punya daftar 'ayat' teks")
    if not isinstance(item["ttd"], dict) or not item["ttd"].get("jabatan"):
        raise ValueError(f"{where}: 'ttd.jabatan' wajib diisi")


def cover_flowables(item, cfg, s):
    """Cover dokumen resmi: logo di tengah, nama perkumpulan, judul, nomor, tahun."""
    flow = [Spacer(1, 1.8 * cm)]
    logo = cfg.get("logo")
    if logo and Path(logo).is_file():
        iw, ih = ImageReader(logo).getSize()
        h = 3.0 * cm
        img = Image(logo, width=iw * h / ih, height=h)
        img.hAlign = "CENTER"
        flow += [img, Spacer(1, 1.2 * cm)]
    flow += [
        Paragraph("PERKUMPULAN", s["cover_kicker"]),
        Spacer(1, 0.2 * cm),
        Paragraph(escape(cfg["nama"].upper()), s["cover_nama"]),
        Spacer(1, 0.6 * cm),
        HRFlowable(width="35%", thickness=1.2, color=colors.black, hAlign="CENTER"),
        Spacer(1, 1.8 * cm),
        Paragraph(escape(item["jenis"]), s["cover_title"]),
        Spacer(1, 0.6 * cm),
        Paragraph(escape(f"Nomor: {item['nomor']}"), s["cover_meta"]),
        Spacer(1, 6.5 * cm),
        Paragraph(escape(f"TAHUN {item['tahun']}"), s["cover_tahun"]),
    ]
    if cfg.get("slogan"):
        flow += [Spacer(1, 0.35 * cm), Paragraph(escape(cfg["slogan"]), s["cover_slogan"])]
    flow.append(PageBreak())
    return flow


def doc_flowables(item, cfg, st):
    s = doc_styles(st)
    avail = PAGE_W - MARGIN_L - MARGIN_R

    story = cover_flowables(item, cfg, s)
    story += [
        Paragraph("MUKADIMAH", s["bab"]),
        Spacer(1, 0.15 * cm),
    ]
    for par in item["mukadimah"]:
        story.append(Paragraph(escape(par), s["mukadimah"]))
    story.append(Spacer(1, 0.4 * cm))

    nomor_pasal = 0
    for i, bab in enumerate(item["bab"], 1):
        story.append(Paragraph(f"BAB {angka_romawi(i)}", s["bab"]))
        story.append(Paragraph(escape(bab["judul"]), s["bab_judul"]))
        for pasal in bab["pasal"]:
            nomor_pasal += 1
            story.append(Paragraph(f"Pasal {nomor_pasal}", s["pasal"]))
            if pasal.get("judul"):
                story.append(Paragraph(escape(pasal["judul"]), s["pasal_judul"]))
            for j, ayat in enumerate(pasal["ayat"], 1):
                label = f"({j}) "
                story.append(Paragraph(
                    escape(label) + escape(ayat), ayat_style(s["ayat"], label),
                ))

    story.append(Spacer(1, 0.5 * cm))
    for par in item["penutup"]:
        story.append(Paragraph(escape(par), s["mukadimah"]))

    ttd = item["ttd"]
    sig = [Spacer(1, 0.6 * cm)]
    if ttd.get("pengantar"):
        sig.append(Paragraph(escape(ttd["pengantar"]), st["plain"]))
        sig.append(Spacer(1, 0.2 * cm))
    sig.append(signature_block(ttd, st, avail, space=1.8 * cm))
    if ttd.get("keterangan"):
        sig.append(Paragraph(escape(ttd["keterangan"]), st["right"]))
    story.append(KeepTogether(sig))

    return story


def generate(cfg_path, data_path, out_dir):
    cfg = load_config(cfg_path)
    payload = json.loads(Path(data_path).read_text(encoding="utf-8"))
    items = payload.get("items") if isinstance(payload, dict) else None
    if not isinstance(items, list) or not items:
        raise ValueError("data: harus objek dengan daftar 'items' yang tidak kosong")
    for i, item in enumerate(items):
        validate(item, i)

    out = Path(out_dir)
    out.mkdir(parents=True, exist_ok=True)
    st = make_styles()
    paths = [out / f"{slug(item['nomor'])}.pdf" for item in items]
    ensure_unique(paths)
    for item, path in zip(items, paths):
        judul = item["jenis"].title()
        build_pdf(
            path, cfg, doc_flowables(item, cfg, st),
            headline=f"{judul} {cfg['nama']}", header_right=f"{judul} — {item['nomor']}",
            title=f"{judul} {cfg['nama']}", cover_first=True,
        )
    combined = merge_pdfs(paths, out / "ad-art.pdf")
    return paths, combined


def main(argv=None):
    args = parse_args(
        "Generate Anggaran Dasar dan Anggaran Rumah Tangga.",
        config=BASE / "config.json", data=BASE / "ad-art.json", out=BASE / "output",
        argv=argv,
    )
    try:
        paths, combined = generate(args.config, args.data, args.out)
    except (ValueError, OSError) as exc:
        print(f"Gagal: {exc}", file=sys.stderr)
        return 1
    for path in paths:
        print(f"  {path}")
    print(f"Gabungan: {combined} ({len(paths)} dokumen)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
