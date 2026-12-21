#!/usr/bin/env python3
"""Surat resmi berkop dengan penomoran otomatis.

Nomor surat dibentuk dari data/database.json (di luar folder template):
    <urut 3 digit>/<config.kode_surat>/<bulan romawi>/<tahun>
Contoh: 001/SWCS/X/2025

Pemakaian: python data/01-template-surat/generate.py [--config ...] [--data ...] [--out ...]
"""
import json
import re
import sys
from pathlib import Path
from xml.sax.saxutils import escape

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))

from reportlab.lib.units import cm
from reportlab.platypus import KeepTogether, Paragraph, Spacer, Table, TableStyle

from engine import (
    MARGIN_L,
    MARGIN_R,
    PAGE_W,
    build_pdf,
    ensure_unique,
    format_tanggal,
    load_config,
    make_styles,
    merge_pdfs,
    parse_args,
    signature_block,
    slug,
)

BASE = Path(__file__).resolve().parent
# Register nomor surat, disimpan di data/database.json (di luar folder template)
DATABASE = BASE.parent / "database.json"
PENUTUP_DEFAULT = (
    "Demikian surat ini kami sampaikan. Atas perhatian dan kerja samanya, "
    "kami sampaikan terima kasih."
)
BULAN_ROMAWI = ["I", "II", "III", "IV", "V", "VI", "VII", "VIII", "IX", "X", "XI", "XII"]


def parse_tanggal(value):
    """YYYY-MM-DD -> (tahun, bulan); format lain ditolak karena dipakai untuk penomoran."""
    m = re.fullmatch(r"(\d{4})-(\d{2})-(\d{2})", str(value).strip())
    if not m or not 1 <= int(m.group(2)) <= 12:
        raise ValueError(f"tanggal harus berformat YYYY-MM-DD, dapat: {value!r}")
    return int(m.group(1)), int(m.group(2))


def load_database(path):
    path = Path(path)
    if not path.exists():
        return {"surat": []}
    data = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(data, dict) or not isinstance(data.get("surat"), list):
        raise ValueError(f"database {path.name}: harus objek dengan daftar 'surat'")
    return data


def save_database(path, db):
    entries = sorted(db["surat"], key=lambda e: (str(e.get("tahun", "")), int(e.get("urut", 0))))
    Path(path).write_text(
        json.dumps({"surat": entries}, indent=2, ensure_ascii=False) + "\n",
        encoding="utf-8",
    )


def format_nomor(urut, kode, bulan, tahun):
    return f"{urut:03d}/{kode}/{BULAN_ROMAWI[bulan - 1]}/{tahun}"


def validate(letter, idx):
    where = f"surat #{idx + 1}"
    for key in ("id", "tanggal", "hal", "tujuan", "isi", "ttd"):
        if not letter.get(key):
            raise ValueError(f"{where}: field '{key}' wajib diisi")
    if not re.fullmatch(r"[A-Za-z0-9._-]+", letter["id"]):
        raise ValueError(f"{where}: 'id' hanya boleh huruf, angka, titik, garis bawah, strip")
    parse_tanggal(letter["tanggal"])
    tujuan = letter["tujuan"]
    if not isinstance(tujuan, dict) or not tujuan.get("nama"):
        raise ValueError(f"{where}: 'tujuan' harus objek dengan 'nama'")
    if not isinstance(letter["isi"], list) or not all(isinstance(p, str) for p in letter["isi"]):
        raise ValueError(f"{where}: 'isi' harus daftar paragraf teks")
    ttd = letter["ttd"]
    for key in ("jabatan", "nama"):
        if not isinstance(ttd, dict) or not ttd.get(key):
            raise ValueError(f"{where}: 'ttd.{key}' wajib diisi")


def resolve_nomor(letters, db, kode):
    """Tetapkan nomor tiap surat.

    - id yang sudah ada di database memakai nomor lamanya (idempoten saat generate ulang)
    - surat baru dengan 'nomor' eksplisit memakai nomor itu (harus belum terpakai)
    - surat baru tanpa 'nomor' mendapat nomor urut berikutnya untuk tahun tersebut
    Entri surat di database ikut diperbarui/ditambahkan.
    """
    by_id = {e["id"]: e for e in db["surat"] if e.get("id")}
    used = {e["nomor"] for e in db["surat"] if e.get("nomor")}
    urut_terakhir = {}
    for e in db["surat"]:
        tahun = e.get("tahun")
        urut_terakhir[tahun] = max(urut_terakhir.get(tahun, 0), int(e.get("urut", 0)))

    for letter in letters:
        tahun, bulan = parse_tanggal(letter["tanggal"])
        entry = by_id.get(letter["id"])
        if entry:
            nomor = entry["nomor"]
            if letter.get("nomor") and letter["nomor"] != nomor:
                raise ValueError(
                    f"surat '{letter['id']}': nomor di data ({letter['nomor']}) "
                    f"berbeda dengan database ({nomor})"
                )
            urut = int(entry["urut"])
        elif letter.get("nomor"):
            nomor = letter["nomor"]
            if nomor in used:
                raise ValueError(f"nomor surat '{nomor}' sudah dipakai surat lain di database")
            m = re.match(r"^(\d+)", nomor)
            urut = int(m.group(1)) if m else 0
            urut_terakhir[tahun] = max(urut_terakhir.get(tahun, 0), urut)
        else:
            urut = urut_terakhir.get(tahun, 0) + 1
            nomor = format_nomor(urut, kode, bulan, tahun)
            while nomor in used:
                urut += 1
                nomor = format_nomor(urut, kode, bulan, tahun)
            urut_terakhir[tahun] = urut

        letter["nomor"] = nomor
        used.add(nomor)
        fields = {
            "id": letter["id"],
            "nomor": nomor,
            "urut": urut,
            "tahun": tahun,
            "tanggal": letter["tanggal"],
            "hal": letter["hal"],
            "tujuan": letter["tujuan"]["nama"],
            "berkas": f"{slug(nomor)}.pdf",
        }
        if entry:
            entry.update(fields)
        else:
            entry = fields
            db["surat"].append(entry)
            by_id[letter["id"]] = entry


def letter_flowables(letter, cfg, st):
    avail = PAGE_W - MARGIN_L - MARGIN_R
    tanggal = format_tanggal(letter["tanggal"])
    tempat = letter.get("tempat", cfg.get("kota", ""))
    tanggal_str = f"{tempat}, {tanggal}" if tempat else tanggal

    rows = [
        ("Nomor", letter["nomor"], f"Tanggal: {tanggal_str}"),
        ("Lampiran", letter.get("lampiran", "-"), ""),
        ("Hal", letter["hal"], ""),
    ]
    data = [
        [
            Paragraph(escape(label), st["plain"]),
            Paragraph(":", st["plain"]),
            Paragraph(escape(value), st["plain"]),
            Paragraph(escape(extra), st["right"]),
        ]
        for label, value, extra in rows
    ]
    col_widths = [2.2 * cm, 0.35 * cm, avail - 2.2 * cm - 0.35 * cm - 6.6 * cm, 6.6 * cm]
    header = Table(
        data,
        colWidths=col_widths,
        style=TableStyle([
            ("VALIGN", (0, 0), (-1, -1), "TOP"),
            ("LEFTPADDING", (0, 0), (-1, -1), 0),
            ("RIGHTPADDING", (0, 0), (-1, -1), 4),
            ("TOPPADDING", (0, 0), (-1, -1), 0),
            ("BOTTOMPADDING", (0, 0), (-1, -1), 1),
        ]),
    )

    story = [header, Spacer(1, 0.6 * cm)]

    tujuan = letter["tujuan"]
    lines = [f"Yth. {tujuan['nama']}"]
    for key in ("jabatan", "instansi", "alamat"):
        if tujuan.get(key):
            lines.append(tujuan[key])
    story.append(Paragraph("<br/>".join(escape(line) for line in lines), st["plain"]))
    story.append(Spacer(1, 0.6 * cm))
    story.append(Paragraph("Dengan hormat,", st["plain"]))
    story.append(Spacer(1, 0.35 * cm))

    for par in letter["isi"]:
        story.append(Paragraph(escape(par), st["body"]))
    story.append(Paragraph(escape(letter.get("penutup", PENUTUP_DEFAULT)), st["body"]))

    story.append(Spacer(1, 0.4 * cm))
    story.append(KeepTogether(signature_block(letter["ttd"], st, avail)))

    tembusan = letter.get("tembusan") or []
    if tembusan:
        block = [Spacer(1, 0.6 * cm), Paragraph("<b>Tembusan:</b>", st["small"])]
        for i, item in enumerate(tembusan, 1):
            block.append(Paragraph(f"{i}. {escape(item)}", st["small"]))
        story.append(KeepTogether(block))

    return story


def generate(cfg_path, data_path, out_dir, db_path=None):
    cfg = load_config(cfg_path)
    kode = cfg.get("kode_surat")
    if not kode:
        raise ValueError("config: field 'kode_surat' wajib diisi untuk penomoran surat")
    letters = json.loads(Path(data_path).read_text(encoding="utf-8"))
    if not isinstance(letters, list) or not letters:
        raise ValueError("data: harus berupa daftar surat yang tidak kosong")
    ids = set()
    for i, letter in enumerate(letters):
        validate(letter, i)
        if letter["id"] in ids:
            raise ValueError(f"surat #{i + 1}: 'id' duplikat: {letter['id']}")
        ids.add(letter["id"])

    db_path = Path(db_path) if db_path else DATABASE
    db = load_database(db_path)
    resolve_nomor(letters, db, kode)

    out = Path(out_dir)
    out.mkdir(parents=True, exist_ok=True)
    st = make_styles()
    paths = [out / f"{slug(letter['nomor'])}.pdf" for letter in letters]
    ensure_unique(paths)
    for letter, path in zip(letters, paths):
        build_pdf(
            path, cfg, letter_flowables(letter, cfg, st),
            headline=f"Surat {letter['nomor']}", header_right=f"Nomor: {letter['nomor']}",
        )
    combined = merge_pdfs(paths, out / "semua-surat.pdf")
    save_database(db_path, db)
    return paths, combined


def main(argv=None):
    args = parse_args(
        "Generate surat resmi berkop dengan penomoran otomatis.",
        config=BASE / "config.json", data=BASE / "surat.json", out=BASE / "output",
        argv=argv,
    )
    try:
        paths, combined = generate(args.config, args.data, args.out)
    except (ValueError, OSError) as exc:
        print(f"Gagal: {exc}", file=sys.stderr)
        return 1
    for path in paths:
        print(f"  {path}")
    print(f"Gabungan: {combined} ({len(paths)} surat)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
