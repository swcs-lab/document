# SWCS Document

Katalog dokumen yang dihasilkan generator di repo ini. Diperbarui setiap kali
dokumen baru dibuat atau di-generate ulang.

## Surat

Tabel ini selalu ada. Isinya output surat dari folder surat tersendiri; output
`data/template-surat/` tidak dicantumkan. Jika belum ada surat, biarkan satu
baris placeholder "Belum ada surat".

| Nomor | Perihal | Tujuan | Halaman | Berkas |
|-------|---------|--------|---------|--------|
| — | Belum ada surat | — | — | — |

## Anggaran Dasar & Anggaran Rumah Tangga — `data/ad-art/`

Dokumen resmi perkumpulan StudyWorkChillSleep. Output: `data/ad-art/output/`.

| Dokumen | Nomor | Halaman | Berkas |
|---------|-------|---------|--------|
| Anggaran Dasar (13 bab, 30 pasal) | 001/AD-SWCS/I/2026 | 8 | `001-AD-SWCS-I-2026.pdf` |
| Anggaran Rumah Tangga (8 bab, 27 pasal) | 002/ART-SWCS/I/2026 | 7 | `002-ART-SWCS-I-2026.pdf` |
| Gabungan AD + ART | — | 15 | `ad-art.pdf` |

## Rilis

Setiap rilis GitHub (`vX.Y.Z`) dibangun oleh GitHub Action
(`.github/workflows/update-release.yml`) saat tag di-push: Action generate ulang
dokumen di runner dan melampirkan PDF-nya (kecuali output `template-surat`).
