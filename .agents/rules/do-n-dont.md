# Aturan DO & DON'T — membuat surat dan dokumen lain

Wajib dibaca sebelum menambah/mengubah template surat, dokumen, engine, atau data.
Pelanggaran aturan di bawah = perubahan belum selesai.

## DO (lakukan)

### Struktur
- **Kode umum di `engine/`, kode khas dokumen di `data/<dokumen>/generate.py`.**
  Template surat ada di `data/template-surat/` (tanpa prefix nomor).
  Folder surat konkret wajib berprefix `nomor_surat-nama_surat`:
  `data/<nomor_surat>-<nama_surat>/`. Dokumen non-surat (mis. `ad-art`)
  memakai namanya sendiri.
- Setiap `generate.py` dokumen menambahkan root repo ke `sys.path`
  (`ROOT = Path(__file__).resolve().parents[2]`) lalu `from engine import ...`.
  Default path dihitung dari `Path(__file__).resolve().parent` (aman dari cwd mana pun).
- **Data mentah di file JSON** (`config.json`, `surat.json`, `ad-art.json`,
  dst.); `generate.py` hanya berisi template, validasi, dan penomoran.
- **Semua aset gambar di `assets/`** di root. Config merujuk path relatif
  terhadap folder `config.json` (mis. `../../assets/logo.png`); `load_config`
  me-resolve-nya. ReportLab hanya menerima PNG — SVG di-raster dulu ke PNG
  (lihat AGENTS.md bagian "Raster logo SVG").
- Setiap template dokumen menyediakan `validate(item, idx)` yang melempar
  `ValueError` berisi pesan jelas (`surat #2: field 'tanggal' wajib diisi`).
- Semua teks dari data user di-`escape()` sebelum masuk `Paragraph`.
- Dokumen banyak item: build per item dengan `build_pdf(...)`, cek nama berkas
  unik dengan `ensure_unique(paths)`, lalu gabung dengan `merge_pdfs(...)`.
- Halaman 1 = kop (kecuali cover dokumen resmi seperti AD/ART pakai
  `cover_first=True`); halaman lanjutan = header ringkas + nomor halaman.
- Blok tanda tangan pakai `signature_block(...)`; blok tanda tangan, penutup,
  dan tembusan dibungkus `KeepTogether` agar tidak terpotong antarhalaman.
- Penomoran surat lewat `data/database.json` (di luar folder template):
  `id` unik per surat, `tanggal` wajib `YYYY-MM-DD`, nomor dibentuk
  `format_nomor` dan tidak di-hardcode di data.
- Setelah mengubah apa pun: jalankan generator, cek dengan pypdf, dan cek
  visual via render PNG (`qlmanage -t`) sebelum commit.
- `README.md` adalah katalog output (judul "SWCS Document") dan **selalu
  diperbarui** setiap ada dokumen baru/berubah (nama, nomor, jumlah halaman,
  nama berkas). **Tabel "Surat" wajib selalu ada** walau belum ada surat (isi
  satu baris placeholder "Belum ada surat"); output `data/template-surat/`
  tidak dicantumkan di tabel itu — hanya surat dari folder surat tersendiri.
  Jangan taruh panduan teknis di README — itu ada di `AGENTS.md`.
- Panduan semver: `assets/semantic-version.webp`.

### Isi & bahasa dokumen
- Isi surat/dokumen berbahasa Indonesia baku, kalimat lengkap, tanpa singkatan
  informal; pakai data yang benar-benar ada di sumber (mis. situs resmi).
- Identitas kop (nama, alamat, kontak, logo) selalu dari `config.json`.
- Tanda tangan yang belum ada datanya ditulis kosong (`ttd.nama: ""`) sehingga
  tampil garis titik untuk diisi, bukan nama karangan.

### Commit & rilis
- Commit memakai Conventional Commits: `feat|fix|docs|refactor|chore`
  (`!(scope)` bila breaking), contoh `feat(template-surat): nomor otomatis`.
- Setelah sesi selesai: commit perubahan (lihat `.agents/workflows/commit-on-finish.md`).
- Rilis dilakukan lewat `.agents/workflows/update-release.md`: lokal hanya
  commit/pull/audit/tag semver `vX.Y.Z` + push tag; GitHub Action
  `.github/workflows/update-release.yml` (dipicu tag; publish pakai
  `softprops/action-gh-release@v2` + `github.token` bawaan, tanpa secret)
  yang generate dokumen dan membuat GitHub Release + lampiran PDF (kecuali
  output template-surat).

## DON'T (jangan)
- Jangan taruh logika umum (kop, margin, style, build, merge, tanggal, slug,
  CLI, tanda tangan) di dalam `generate.py` dokumen — pindahkan ke `engine/`.
- Jangan mengubah `engine/` untuk kepentingan satu dokumen saja; API baru engine
  harus dipakai bersama, diekspor di `engine/__init__.py`, dan dicatat di AGENTS.md.
- Jangan menaruh gambar di folder `data/` atau `engine/`; jangan rujuk SVG
  langsung ke ReportLab.
- Jangan menulis `nomor` surat manual di data kalau nomor otomatis cukup;
  jangan mengedit `data/database.json` manual untuk menaikkan urutan; jangan
  pernah membuat nomor surat ganda.
- Jangan menerima `tanggal` bebas untuk template surat (harus `YYYY-MM-DD`
  karena dipakai penomoran).
- Jangan membuat kop surat atau nomor halaman di halaman cover AD/ART
  (`cover_first=True`).
- Jangan memakai `TA_JUSTIFY` untuk ayat bernomor tanpa hanging indent
  (selebar label `(n) `) — garis baris kedua jadi tidak sejajar.
- Jangan commit `data/*/output/`, `preview/`, `.venv/`, atau berbagi data
  rahasia; jangan menambah dependency baru bila ReportLab + pypdf cukup.
- Jangan mengarang nama orang, tanggal penetapan, nomor dokumen, alamat, atau
  kontak; gunakan placeholder/field kosong yang jelas.
- Jangan push paksa (`--force`) atau menimpa tag yang sudah ada saat rilis.
- Jangan membuat/mengunggah GitHub Release atau asetnya dari mesin lokal —
  lampiran release harus berasal dari runner GitHub Action.
- Jangan menandai rilis kalau belum ada perubahan terverifikasi.
