# Generator dokumen berkop (Python + ReportLab)

Engine bersama ada di `engine/`. Tiap jenis dokumen punya foldernya sendiri di
`data/`: template surat di `data/template-surat/`, dokumen non-surat (mis.
`ad-art`) pakai nama sendiri, dan folder surat konkret wajib berprefix
`nomor_surat-nama_surat` (`data/<nomor_surat>-<nama_surat>/`).

```
engine/                 # kode inti, dipakai semua jenis dokumen
  __init__.py           # API publik: build_pdf, load_config, merge_pdfs, ...
  kop.py                # kop surat, header halaman lanjutan, footer, margin
  document.py           # style teks, build PDF, gabung PDF, format tanggal, slug
  cli.py                # argumen CLI standar (--config/--data/--out)
data/
  database.json         # register nomor surat yang sudah terbit (di luar folder template)
  template-surat/       # template surat (tanpa prefix nomor)
    generate.py         # template surat + penomoran otomatis; import engine
    config.json         # identitas kop + kode_surat
    surat.json          # data surat (array, tanpa nomor)
    output/             # hasil generate (dibuat saat generate)
  ad-art/
    generate.py           # template Anggaran Dasar / Anggaran Rumah Tangga
    config.json           # identitas kop perkumpulan + slogan
    ad-art.json           # { "items": [ AD, ART ] }
    output/               # 001-AD-...pdf, 002-ART-...pdf, ad-art.pdf
assets/                 # semua aset gambar: logo.svg (sumber) + logo.png (dipakai PDF)
test_generate.py        # (dihapus) — lihat AGENTS.md untuk cara verifikasi
preview/                # PNG hasil render untuk cek visual (opsional)
```

## Pakai

```bash
python3 -m venv .venv && .venv/bin/pip install -r requirements.txt
.venv/bin/python data/template-surat/generate.py
.venv/bin/python data/ad-art/generate.py
.venv/bin/python data/template-surat/generate.py --data data/template-surat/surat.json --out /tmp/out
```

Panduan lengkap untuk kontributor/agent ada di `AGENTS.md`.

Default path mengikuti lokasi `generate.py`, jadi bisa dijalankan dari cwd mana pun.

Output `data/template-surat/output/`:

- `<nomor-surat>.pdf` — satu surat satu file
- `semua-surat.pdf` — semua surat digabung

## Penomoran surat (`database.json`)

Nomor dibentuk otomatis: `<urut 3 digit>/<kode_surat>/<bulan romawi>/<tahun>`,
mis. `001/SWCS/X/2025`. Nomor urut berjalan per tahun dan tercatat di
`data/database.json` (di luar folder template, satu tingkat di atas folder dokumen).

- Generate ulang surat yang sama (dicocokkan lewat `id`) memakai nomor lama —
tidak menambah nomor.
- Surat baru mendapat urut berikutnya; tahun baru mulai lagi dari 001.
- `nomor` boleh diisi manual di data asalkan belum terpakai.
- Database ditulis hanya setelah semua PDF berhasil dibuat.

Detail aturan lengkap ada di `AGENTS.md`.

## AD/ART (`data/ad-art/`)

Dokumen Anggaran Dasar dan Anggaran Rumah Tangga perkumpulan
StudyWorkChillSleep, isi bersumber dari studyworkchillsleep.web.id. Cover
bergaya dokumen resmi (logo di tengah, nama perkumpulan, judul, nomor, tahun,
slogan — tanpa kop surat dan tanpa nomor halaman); halaman isi memakai header
ringkas.

```bash
.venv/bin/python data/ad-art/generate.py
```

Output `data/ad-art/output/`: `001-AD-SWCS-I-2026.pdf` (8 hal),
`002-ART-SWCS-I-2026.pdf` (7 hal), dan gabungan `ad-art.pdf` (15 hal).
Satu file `ad-art.json` berisi `{ "items": [ ... ] }`: tiap item punya
`jenis`, `nomor`, `tahun`, `mukadimah`, `bab` (judul + pasal berisi ayat),
`penutup`, dan `ttd`. Bab/Pasal/Ayat dinomori otomatis, nama penanda tangan
kosong akan tampil sebagai garis titik untuk diisi. Detail skema ada di
`AGENTS.md`.

## Menambah jenis dokumen baru

Buat `data/<nama-dokumen>/` (template surat tetap `data/template-surat/`;
folder surat konkret wajib `data/<nomor_surat>-<nama_surat>/`) dengan
`generate.py` sendiri yang meng-import engine:

```python
import sys
from pathlib import Path
ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))

from engine import build_pdf, load_config, make_styles, merge_pdfs, parse_args, slug

def generate(cfg_path, data_path, out_dir):
    cfg = load_config(cfg_path)
    # baca data, susun flowables (Paragraph/Table/Spacer), lalu:
    paths = [Path(out_dir) / f"{slug(doc['nomor'])}.pdf" for doc in docs]
    # build_pdf(path, cfg, flowables, headline=..., header_right=...)
```

`build_pdf` otomatis memasang kop surat di halaman 1 dan header ringkas
(nama instansi + `header_right`) plus nomor halaman di halaman lanjutan.

## Kop surat (`data/<dok>/config.json`)

| Field    | Keterangan |
|----------|------------|
| `nama`   | Nama instansi (wajib) |
| `alamat` | Alamat (wajib) |
| `kontak` | Telepon / email / website (opsional) |
| `kota`   | Kota default untuk tanggal bila dokumen tidak punya `tempat` |
| `logo`   | Path gambar relatif terhadap folder `config.json`, mis. `../../assets/logo.png` (opsional; hilang = tanpa logo) |
| `kode_surat` | Kode instansi untuk penomoran surat (wajib untuk template surat), mis. `SWCS` |
| `slogan` | Slogan di cover (dipakai ad-art) |

## Data surat (`data/template-surat/surat.json`)

Array objek surat (nomor tidak ditulis — otomatis dari `database.json`):

| Field       | Wajib | Keterangan |
|-------------|-------|------------|
| `id`        | ya    | Kunci unik surat (huruf/angka/`.`/`_`/`-`) untuk penomoran idempoten |
| `tanggal`   | ya    | Harus `YYYY-MM-DD` (diformat ke "12 Oktober 2025" dan dipakai untuk nomor) |
| `hal`       | ya    | Perihal |
| `isi`       | ya    | Daftar paragraf |
| `ttd`       | ya    | `{ "jabatan", "nama", "nip"? }` |
| `tujuan`    | ya    | `{ "nama", "jabatan"?, "instansi"?, "alamat"? }` |
| `nomor`     | -     | Nomor manual (opsional), harus belum terpakai |
| `lampiran`  | -     | Default `-` |
| `tempat`    | -     | Kota di depan tanggal |
| `penutup`   | -     | Paragraf penutup; ada default |
| `tembusan`  | -     | Daftar teks |

## Catatan

- Kop surat hanya di halaman 1; halaman lanjutan memakai header ringkas dan nomor halaman.
- Blok tanda tangan dan tembusan dijaga menyatu (tidak terpotong antar halaman).
- Panjang `nama`/`alamat`/`kontak` di kop tidak di-wrap otomatis; pakai teks satu baris yang wajar.
