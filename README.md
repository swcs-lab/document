# SWCS Document

Katalog dokumen yang dihasilkan generator di repo ini. Diperbarui setiap kali
dokumen baru dibuat atau di-generate ulang.

## Surat — `data/template-surat/`

Surat resmi A4 berkop StudyWorkChillSleep. Output: `data/template-surat/output/`.

| Nomor | Perihal | Tujuan | Halaman | Berkas |
|-------|---------|--------|---------|--------|
| 001/SWCS/X/2025 | Undangan Rapat Koordinasi | Bapak Andi Pratama — PT Mitra Sejahtera | 1 | `001-SWCS-X-2025.pdf` |
| 002/SWCS/X/2025 | Permohonan Data Dukung | Ibu Siti Rahayu — PT Mitra Sejahtera | 1 | `002-SWCS-X-2025.pdf` |
| 003/SWCS/X/2025 | Penyampaian Laporan Hasil Kegiatan | Bapak Hendra Wijaya — Pemerintah Kota Contoh | 2 | `003-SWCS-X-2025.pdf` |
| — | Gabungan seluruh surat | — | 4 | `semua-surat.pdf` |

`database.json` (register nomor surat): `data/database.json` — 3 surat terbit
(urut 1–3 tahun 2025).

## Anggaran Dasar & Anggaran Rumah Tangga — `data/ad-art/`

Dokumen resmi perkumpulan StudyWorkChillSleep. Output: `data/ad-art/output/`.

| Dokumen | Nomor | Halaman | Berkas |
|---------|-------|---------|--------|
| Anggaran Dasar (13 bab, 30 pasal) | 001/AD-SWCS/I/2026 | 8 | `001-AD-SWCS-I-2026.pdf` |
| Anggaran Rumah Tangga (8 bab, 27 pasal) | 002/ART-SWCS/I/2026 | 7 | `002-ART-SWCS-I-2026.pdf` |
| Gabungan AD + ART | — | 15 | `ad-art.pdf` |

## Rilis

Setiap rilis GitHub (`vX.Y.Z`, dibuat lokal via `gh release create`) melampirkan
PDF hasil generate dari semua folder dokumen di `data/` kecuali output
`data/template-surat/`.
