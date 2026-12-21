# AGENTS.md

Panduan untuk agent/kontributor yang mengubah repo ini.

## Apa isi repo ini

Generator dokumen PDF berkop (surat, dan nantinya surat/dokumen lain) memakai
Python + ReportLab. Kode generik (engine) dipakai bersama; tiap jenis dokumen
punya folder sendiri di `data/`.

```
engine/                     # kode inti, TIDAK spesifik satu jenis dokumen
  __init__.py               # API publik yang di-import generate.py dokumen
  kop.py                    # kop surat, header halaman lanjutan, footer, margin, load_config
  document.py               # style teks, build_pdf, merge_pdfs, format_tanggal, slug, ensure_unique
  cli.py                    # parse_args (--config/--data/--out)
assets/                     # SEMUA aset gambar (logo, dll) disimpan di sini
  logo.svg                  # sumber SVG (simbol reversed StudyWorkChillSleep)
  logo.png                  # hasil raster di atas tile gelap; dipakai config
  semantic-version.webp     # panduan visual major/minor/patch (referensi rilis)
data/
  database.json             # register nomor surat lintas template (di luar folder dokumen)
  template-surat/           # template surat (folder template, TANPA prefix nomor)
    generate.py             # template + validasi + penomoran otomatis surat, import engine
    config.json             # identitas kop surat (nama/alamat/kontak/kota/logo/kode_surat)
    surat.json              # data mentah surat (array; tanpa nomor)
    output/                 # hasil generate (git-ignored, dibuat ulang)
  ad-art/                   # Anggaran Dasar + Anggaran Rumah Tangga (bukan surat, tanpa prefix)
    generate.py             # template AD/ART (cover resmi, bab/pasal/ayat), import engine
    config.json             # identitas kop (StudyWorkChillSleep) + slogan
    ad-art.json             # { "items": [ AD, ART ] }
    output/                 # hasil generate (git-ignored)
preview/                    # PNG hasil render untuk cek visual (git-ignored)
.agents/
  rules/do-n-dont.md        # aturan DO & DON'T pembuatan surat/dokumen (wajib)
  workflows/update-release.md    # alur rilis lokal via gh CLI (ada mermaid)
  workflows/commit-on-finish.md  # commit otomatis di akhir sesi (ada mermaid)
.gitignore                  # .venv/, __pycache__/, data/*/output/, preview/, dll
README.md                   # katalog output dokumen (judul "SWCS Document"), selalu di-update
requirements.txt            # reportlab, pypdf
```

`.github/workflows/update-release.yml` adalah satu-satunya workflow Actions;
lihat bagian "Status repo & git".

## Status repo & git

- Remote: `origin` = `https://github.com/swcs-lab/document.git`, branch `main`.
- Push/pull/tag lokal memakai login `gh auth` user (HTTPS).
- GitHub Action `.github/workflows/update-release.yml` dipicu tag `v*.*.*`
  (atau `workflow_dispatch` dengan input `tag`): generate semua dokumen di
  runner, kumpulkan `data/*/output/*.pdf` kecuali `data/template-surat/output/`
  dengan prefix `<nama-dokumen>--`, susun catatan rilis, lalu publish lewat
  `uses: softprops/action-gh-release@v2` (`body_path`, `files`,
  `overwrite_files: true`). Tidak ada secret yang perlu diisi: action itu pakai
  `github.token` bawaan runner (cukup `permissions: contents: write`). Aset/
  lampiran release selalu berasal dari runner, bukan dari mesin lokal.
- Tag rilis yang ada: `v0.1.0` (rilis pertama). Rilis berikutnya sesuai semver
  (lihat `.agents/workflows/update-release.md`).
- `.gitignore`: `.venv/`, `__pycache__/`, `*.py[cod]`, `data/*/output/`,
  `preview/`, `.DS_Store`. Yang TIDAK di-ignore: `assets/`, `data/database.json`,
  `data/*/config.json`, `data/*/*.json`, `data/*/generate.py`.
- Commit di akhir sesi mengikuti `.agents/workflows/commit-on-finish.md`
  (tidak push). Pull + push + tag hanya lewat
  `.agents/workflows/update-release.md`; lampiran + Release dibuat oleh Action
  setelah tag di-push (lokal hanya verifikasi `gh run list` / `gh release view`).

## Checklist anti-lupa (cek sebelum menutup pekerjaan)

- [ ] Dokumen baru/surat baru ikut aturan folder di `data/` (template surat:
      `template-surat`; surat konkret: `<nomor_surat>-<nama_surat>`; non-surat:
      namanya sendiri) dan `generate.py`-nya meng-import `engine`.
- [ ] Kode umum masuk `engine/` (bukan di `generate.py` dokumen); API baru
      engine diekspor di `engine/__init__.py`.
- [ ] Aset gambar di `assets/` (path relatif terhadap `config.json`; SVG
      di-raster dulu ke PNG); semua rujukan config menunjuk file yang ada.
- [ ] Data di JSON: `id` unik, `tanggal` ISO, tanpa `nomor` hardcode; nomor surat
      lewat `data/database.json` (bukan di dalam folder template).
- [ ] `data/database.json` tidak diedit manual untuk menaikkan nomor; generate
      ulang idempoten; nomor bentrok ditolak; riwayat entri tidak dihapus.
- [ ] Semua teks user di-`escape()`; validasi `ValueError` pesan jelas; nama
      berkas unik (`ensure_unique`).
- [ ] Layout: kop hanya halaman 1; halaman lanjutan ber-header ringkas + nomor
      halaman; cover AD/ART polos (`cover_first=True`, tanpa kop/nomor halaman);
      blok tanda tangan (`signature_block`), penutup, tembusan `KeepTogether`.
- [ ] `README.md` ("SWCS Document") diperbarui: tabel "Surat" SELALU ada (baris
      placeholder "Belum ada surat" bila kosong; tidak memuat output
      `template-surat`), katalog dokumen non-surat selalu akurat (nomor,
      halaman, berkas), tanpa panduan teknis.
- [ ] Dokumen/aturan lain yang terdampak ikut diperbarui: `AGENTS.md`,
      `.agents/rules/do-n-dont.md`, `.agents/workflows/*.md`, `README.md`.
- [ ] Verifikasi dijalankan: generate semua template, cek halaman/teks pypdf,
      render preview (`qlmanage -t`) bila kop/cover/layout/aset berubah.
- [ ] Commit Conventional Commits dengan body daftar perubahan; working tree
      bersih (lihat commit-on-finish). Push/tag hanya saat diminta lewat
      update-release (termasuk audit setelah pull); Release + lampiran dibuat
      GitHub Action setelah tag di-push (jangan unggah aset dari lokal).

## Menjalankan

```bash
python3 -m venv .venv && .venv/bin/pip install -r requirements.txt
.venv/bin/python data/template-surat/generate.py      # default path ikut lokasi generate.py
.venv/bin/python data/template-surat/generate.py --config ... --data ... --out ...
.venv/bin/python data/ad-art/generate.py
```

Output template surat: `<out>/<slug-nomor>.pdf` per surat + `<out>/semua-surat.pdf` gabungan. `data/database.json` (di luar folder template) ikut diperbarui dengan nomor yang terbit.

Shell di mesin ini membungkus `find` (rtk) dan menolak `-not`/`-exec`; pakai
`ls`, `rg`, atau `find` tanpa predikat majemuk.

## Aturan struktur (wajib diikuti)

- **Engine di `engine/`, bukan di folder dokumen.** Logika yang bisa dipakai
  lebih dari satu jenis dokumen (kop, margin, style, build, merge, tanggal,
  slug, CLI) masuk `engine/`. `generate.py` di `data/<dokumen>/` hanya berisi
  hal khas dokumen itu: skema data, validasi field, dan susunan flowables.
- **Satu jenis dokumen = satu folder di `data/`** berisi `generate.py` (raw
  code), data mentah (`*.json`), `config.json` (instansi), dan `output/`
  (hasil, dibuat saat generate).
- **Penamaan folder di `data/`**:
  - Template surat: `data/template-surat/` (tanpa prefix nomor).
  - Folder surat/dokumen surat konkret: wajib berprefix
    `nomor_surat-nama_surat`, yaitu `data/<nomor_surat>-<nama_surat>/`
    (contoh: `data/001-SWCS-X-2025-undangan-rapat/`).
  - Dokumen non-surat (mis. `ad-art`) memakai namanya sendiri tanpa prefix.
- **Semua aset gambar disimpan di `assets/` di root** (logo, tanda tangan,
  stempel, cap, kop, dll). Jangan taruh gambar di dalam `data/<dokumen>/` atau
  `engine/`. Rujuk dari config dengan path relatif terhadap folder config,
  mis. `data/template-surat/config.json` -> `"logo": "../../assets/logo.png"`.
  `load_config` me-resolve path relatif terhadap folder `config.json`
  (bukan cwd) dan mengubahnya jadi absolut.
- ReportLab tidak bisa membaca SVG. Logo saat ini: `assets/logo.svg` (sumber,
  simbol reversed putih) di-raster jadi `assets/logo.png` di atas tile gelap
  `#17140f` (karena simbol putih tidak terlihat di kertas putih). Kalau ganti
  logo SVG, raster ulang dengan Chrome headless (lihat bagian "Raster logo SVG").
  Config merujuk `logo.png`.
- Setiap `generate.py` dokumen harus menambahkan root repo ke `sys.path`:

  ```python
  ROOT = Path(__file__).resolve().parents[2]
  sys.path.insert(0, str(ROOT))
  from engine import build_pdf, load_config, make_styles, merge_pdfs, parse_args, slug
  ```
  Default path (`config.json`, data, `output/`) dihitung dari
  `Path(__file__).resolve().parent`, jadi aman dijalankan dari cwd mana pun.
- Jangan menimpa berkas hasil: nama berkas output unik (pakai `ensure_unique`
  sebelum build; nomor duplikat ditolak).
- **`README.md` = katalog output** (judul "SWCS Document"): hanya berisi daftar
  dokumen yang dihasilkan (nomor, judul, halaman, berkas) dan selalu
  diperbarui saat generate; panduan teknis tinggal di `AGENTS.md`. **Tabel
  "Surat" wajib selalu ada** (walau kosong -> baris placeholder "Belum ada
  surat"); isinya hanya surat dari folder surat konkret
  (`data/<nomor_surat>-<nama_surat>/`), output `data/template-surat/` TIDAK
  dicantumkan di tabel itu. Dokumen non-surat (mis. AD/ART) punya bagian tabel
  sendiri.
- **Penomoran surat lewat `database.json`** — lihat bagian "Penomoran surat
  & database.json"; jangan hardcode `nomor` di data kalau tidak perlu.
- Teks dari data user selalu di-`escape()` sebelum masuk `Paragraph`.
- Jangan tambah dependency baru jika ReportLab/pypdf cukup.

## API engine (`from engine import ...`)

- `load_config(path)` -> dict config; wajib `nama` & `alamat`; `logo` relatif
  di-resolve terhadap folder config (bukan cwd). `kode_surat` wajib untuk
  template surat (dipakai `format_nomor`); `kota` dipakai surat sebagai default
  tempat; `slogan` dipakai cover AD/ART.
- `make_styles()` -> dict style: `body` (justify 11pt/16), `plain` (kiri),
  `right`, `sig`, `sig_bold`, `small` (9pt).
- `build_pdf(dest, cfg, flowables, headline="", header_right="", title="", cover_first=False)` ->
  `SimpleDocTemplate` A4: halaman 1 pakai kop surat lengkap, halaman lanjutan
  pakai header ringkas (nama instansi kiri, `header_right` kanan) + nomor
  halaman di footer. `cover_first=True` membuat halaman 1 polos tanpa kop dan
  tanpa nomor halaman (dipakai cover AD/ART); halaman lanjutan tetap ber-header.
- `signature_block(ttd, st, avail, space=1.9*cm, width=6.5*cm)` -> `Table` blok
  tanda tangan rata kanan (`jabatan`, spasi tanda tangan, `nama` bergaris
  bawah, `nip` opsional). `nama` kosong -> garis titik `(......)` untuk diisi.
  Dipakai template-surat dan ad-art; bungkus dengan `KeepTogether` agar utuh.
- `merge_pdfs(paths, dest)` -> gabungan PDF (pypdf).
- `format_tanggal("2025-10-12")` -> `"12 Oktober 2025"`; teks lain apa adanya.
- `slug(text)` -> nama berkas aman.
- `ensure_unique(paths)` -> `ValueError` kalau ada path kembar.
- `parse_args(desc, config=..., data=..., out=..., argv=None)`.
- Konstanta: `PAGE_W`, `PAGE_H` (A4), `MARGIN_L` 3cm, `MARGIN_R` 2cm,
  `MARGIN_B` 2cm, `MARGIN_T` (ruang kop, 4.35cm), `BULAN`, `draw_kop`.

### Kop surat (`engine/kop.py`)

- Logo di kiri margin, tinggi maks 2.1cm, lebar maks 3.5cm, proporsional.
- Teks tengah: nama 16pt bold, alamat 9.5pt, kontak 9pt (opsional).
- Garis ganda (2pt + 0.6pt) di y = tinggi halaman - `KOP_RULE_Y` (3.65cm);
  `MARGIN_T = KOP_RULE_Y + 0.7cm`.
- Kop hanya di halaman 1; `first_page`/`later_page` adalah callback
  `onFirstPage`/`onLaterPages`, konteks lewat `doc.ctx`.
- Panjang `nama`/`alamat`/`kontak` tidak di-wrap otomatis (teks satu baris).

## Menambah jenis dokumen baru

1. Buat `data/<nama-dokumen>/` dengan `config.json`, data JSON, dan
   `generate.py`. Template surat ada di `data/template-surat/`; folder surat
   konkret wajib `data/<nomor_surat>-<nama_surat>/`.
2. `generate.py`: `validate(item, idx)` yang melempar `ValueError` berisi
   pesan jelas, `flowables(item, cfg, st)` yang mengembalikan list flowables,
   `generate(cfg_path, data_path, out_dir)` yang me-build tiap item lewat
   `build_pdf(...)` lalu `merge_pdfs(...)`, dan `main(argv=None)` yang memakai
   `parse_args` + `try/except (ValueError, OSError)` lalu exit 1.
3. Tambahkan baris dokumen baru di `README.md` (katalog; judul dokumen, nomor,
   halaman, berkas), atau lengkapi tabel "Surat" bila dokumennya surat dari
   folder surat konkret (output `template-surat` tidak dicantumkan).
4. Ikuti `.agents/rules/do-n-dont.md`; aset gambar ke `assets/`; output di
   `output/` (git-ignored). Artefak rilis otomatis diambil GitHub Action dari
   `data/*/output/*.pdf` kecuali `template-surat`.
5. Jangan mengubah `engine/` kecuali memang perlu untuk semua dokumen; kalau
   perlu API baru di engine, update `engine/__init__.py` dan dokumen ini.

## Data surat (`data/template-surat/surat.json`)

Array objek surat. **Tanpa `nomor`** — nomor dibentuk otomatis dari
`database.json` (lihat bagian berikut).

| Field      | Wajib | Keterangan |
|------------|-------|------------|
| `id`       | ya    | Kunci unik surat (huruf/angka/`.`/`_`/`-`); dipakai untuk idempotensi penomoran |
| `tanggal`  | ya    | Harus `YYYY-MM-DD` (tahun & bulan dipakai untuk nomor dan teks tanggal) |
| `hal`      | ya    | Perihal |
| `isi`      | ya    | Daftar paragraf |
| `ttd`      | ya    | `{ "jabatan", "nama", "nip"? }` |
| `tujuan`   | ya    | `{ "nama", "jabatan"?, "instansi"?, "alamat"? }` |
| `nomor`    | -     | Nomor manual (opsional); harus belum terpakai di database |
| `lampiran` | -     | Default `-` |
| `tempat`   | -     | Kota di depan tanggal (default `config.kota`) |
| `penutup`  | -     | Paragraf penutup (ada default) |
| `tembusan` | -     | Daftar teks |

Layout: header tabel Nomor/Lampiran/Hal + tanggal kanan, blok "Yth.",
"Dengan hormat,", paragraf justify, blok tanda tangan kanan (jaga menyatu
dengan `KeepTogether`), tembusan kecil (juga `KeepTogether`).

## Penomoran surat & `database.json`

Skema nomor (fungsi `format_nomor` di `data/template-surat/generate.py`):

```
<urut 3 digit>/<config.kode_surat>/<bulan romawi>/<tahun>     -> 001/SWCS/X/2025
```

- `urut` berjalan per **tahun** (mulai 1 tiap ganti tahun) dan diambil dari
  nilai tertinggi yang pernah tercatat di database untuk tahun itu + 1.
- bulan diambil dari `tanggal` surat (X = Oktober, XI = November, dst.);
  `tahun` mengikuti tanggal.
- `kode_surat` wajib ada di `config.json` (mis. `"kode_surat": "SWCS"`).
- `database.json` berada di **`data/database.json`** (di luar folder template
  surat, satu tingkat di atas folder dokumen); dibuat otomatis kalau belum ada
  dan hanya ditulis setelah semua PDF berhasil dibuat.
- Isi `database.json`: `{ "surat": [ { "id", "nomor", "urut", "tahun",
  "tanggal", "hal", "tujuan", "berkas" } ] }`, diurutkan per tahun lalu `urut`.

Aturan penentuan nomor (`resolve_nomor`), berurutan:

1. `id` sudah ada di database -> pakai `nomor` lamanya (generate ulang
   idempoten; kalau `nomor` di data berbeda dari database -> `ValueError`).
2. `id` baru + `nomor` eksplisit di data -> dipakai, wajib belum terpakai;
   `urut` diambil dari digit di depan nomor (kalau ada).
3. `id` baru tanpa `nomor` -> `urut` berikutnya untuk tahun tersebut.

Entri database untuk id yang tidak ada di data saat ini dibiarkan (riwayat
tetap tersimpan). Jangan edit `database.json` manual untuk menaikkan nomor;
ubah data lalu generate. Nomor manual yang bentrok atau `id` duplikat di data
ditolak dengan `ValueError` (exit 1).

## Raster logo SVG

ReportLab hanya menerima PNG/gambar raster. Untuk mengubah `assets/*.svg`
menjadi PNG transparan di atas tile gelap:

```bash
cat > /tmp/logo.html <<'EOF'
<!doctype html><html><body style="margin:0;background:transparent">
<div style="width:512px;height:512px;background:#17140f;border-radius:112px;
flex;align-items:center;justify-content:center;display:flex">
  <img src="file://$PWD/assets/logo.svg" style="width:336px;height:336px">
</div></body></html>
EOF
"/Applications/Google Chrome.app/Contents/MacOS/Google Chrome" --headless=new \
  --disable-gpu --hide-scrollbars --window-size=512,512 \
  --default-background-color=00000000 --screenshot=assets/logo.png /tmp/logo.html
```

Tile gelap opsional: pakai `background:transparent` lalu ganti `<div>` jadi
`<img>` langsung kalau logonya memang berwarna untuk kertas putih.

## Data AD/ART (`data/ad-art/ad-art.json`)

Objek `{ "items": [ ... ] }`; tiap item = satu dokumen (AD dan ART terpisah,
lalu digabung ke `output/ad-art.pdf`).

| Field       | Wajib | Keterangan |
|-------------|-------|------------|
| `jenis`     | ya    | `ANGGARAN DASAR` / `ANGGARAN RUMAH TANGGA` (judul cover) |
| `nomor`     | ya    | Nomor dokumen; jadi nama berkas; duplikat ditolak |
| `tahun`     | ya    | Tahun di cover & keterangan tanda tangan |
| `mukadimah` | ya    | Daftar paragraf pembuka |
| `bab`       | ya    | Daftar `{ "judul", "pasal": [ { "judul"?, "ayat": [teks] } ] }` |
| `penutup`   | ya    | Daftar paragraf setelah bab terakhir |
| `ttd`       | ya    | `{ "pengantar"?, "jabatan", "nama"?, "nip"?, "keterangan"? }` |

Template (`data/ad-art/generate.py`):

- Halaman 1 = cover resmi AD/ART (`cover_first=True`, tanpa kop dan tanpa
  nomor halaman): logo perkumpulan di tengah (3cm), "PERKUMPULAN", nama
  perkumpulan (`cfg.nama` huruf besar), garis, judul jenis 24pt, nomor, jarak
  kosong, `TAHUN <tahun>`, dan `cfg.slogan` (miring, abu-abu). Lalu `PageBreak`.
- Halaman 2 dst. pakai header ringkas engine: kiri `cfg.nama`, kanan
  `<Judul> — <nomor>`.
- `MUKADIMAH`, lalu `BAB <angka romawi>` + judul bab; `Pasal N` dinomori
  otomatis berurutan lintas bab; ayat `(1)`, `(2)`, ... dinomori otomatis per
  pasal dengan hanging indent selebar label (`stringWidth`).
- Heading bab/pasal memakai `keepWithNext=1` agar tidak yatim di dasar halaman.
- Penutup + `signature_block` + keterangan dibungkus `KeepTogether`.
- Gabungan: `output/ad-art.pdf`; per dokumen: `output/<slug-nomor>.pdf`.

## Workflow & aturan agent (`.agents/`)

- `.agents/rules/do-n-dont.md` — aturan DO & DON'T membuat surat/dokumen
  (wajib dibaca sebelum mengubah engine, template, data, atau aset).
- `.agents/workflows/update-release.md` — alur rilis: trigger "update release" /
  "silahkan di release" / "save surat" -> commit -> pull --rebase -> **audit
  perubahan yang masuk: cek ulang penomoran (database.json: duplikat nomor/id/
  urut), generate + verifikasi ulang, revisi + commit fix bila bentrok** ->
  analisa semver (major/minor/patch dari Conventional Commits; panduan visual
  `assets/semantic-version.webp`) -> perbarui README katalog -> push `main` ->
  tag `vX.Y.Z` + push tag -> **GitHub Action
  `.github/workflows/update-release.yml`** yang generate dokumen di runner dan
  membuat/perbarui GitHub Release + lampiran PDF -> verifikasi via `gh run`/
  `gh release view`.
- `.agents/workflows/commit-on-finish.md` — commit otomatis menjelang sesi
  selesai (Conventional Commits + daftar perubahan di body); tidak push.
- Aset rilis = semua `data/*/output/*.pdf` kecuali `data/template-surat/output/`
  (diberi prefix `<nama-dokumen>--`), dibangun & diunggah oleh Action — **jangan
  buat/unggah release dari mesin lokal**.

Alur kerja normal: ikuti `commit-on-finish.md` di akhir sesi; bila user minta
rilis, lanjut ke `update-release.md`.

Catatan diagram Mermaid di file workflow: label node/edge yang berisi tanda
kurung `()`, titik dua, atau karakter khusus WAJIB dibungkus tanda kutip, mis.
`D4["Revisi + commit fix(...)"]` dan `N4 -->|"data/database.json"| N5`; kalau
tidak, parser Mermaid gagal (error `got 'PS'`). Edit diagram lalu cek ulang
sintaksnya.

Aturan rilis penting (ringkas): lampiran & Release dibuat GitHub Action
(`.github/workflows/update-release.yml`, `softprops/action-gh-release@v2`,
tanpa secret) setelah tag di-push — jangan upload dari lokal; `data/template-surat/output/` TIDAK pernah
masuk README maupun lampiran release; audit setelah pull wajib (cek penomoran
`database.json` + revisi bila bentrok) sebelum tag; README diperbarui sebelum
push rilis.

## Verifikasi (tidak ada file test otomatis)

`test_generate.py` sudah dihapus. Setelah mengubah engine/template:

1. Jalankan `data/template-surat/generate.py` dan `data/ad-art/generate.py`
   (dan `--out` ke folder temp bersama salinan data untuk memastikan CLI dan
   penomoran jalan; folder `output/` masuk git-ignore, `data/database.json`
   TIDAK di-ignore).
2. Cek jumlah halaman dan teks kop dengan pypdf:

   ```bash
   .venv/bin/python -c "
   from pypdf import PdfReader
   for f in ['data/template-surat/output/001-SWCS-X-2025.pdf',
             'data/ad-art/output/001-AD-SWCS-I-2026.pdf']:
       r = PdfReader(f); print(f, len(r.pages), 'hal'); print(r.pages[0].extract_text()[:200])"
   ```

3. Cek visual: render halaman 1 ke PNG lalu lihat gambarnya:

   ```bash
   qlmanage -t -s 1400 -o preview data/template-surat/output/001-SWCS-X-2025.pdf
   ```
   (untuk halaman >1, potong halamannya dulu via pypdf ke PDF sementara).

Yang perlu dicek: kop tidak menabrak garis ganda, tanggal tidak pecah baris,
header+nomor halaman ada di halaman lanjutan, tanda tangan/tembusan tidak
terpotong, surat panjang >1 halaman, data rusak/nomor duplikat ditolak
dengan pesan jelas (exit 1), dan penomoran idempoten (generate dua kali tidak
menambah urut; surat baru dapat urut berikutnya; tahun baru mulai dari 001).
Untuk AD/ART: cover polos tanpa kop/nomor halaman, logo di tengah, halaman 2
ber-header ringkas + nomor halaman.
