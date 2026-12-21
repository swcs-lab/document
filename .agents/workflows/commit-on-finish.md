# Workflow: commit-on-finish

Dijalankan **menjelang sesi chat selesai** (setelah pekerjaan user selesai
dikerjakan dan diverifikasi), supaya semua perubahan tercatat dan
`.agents/workflows/update-release.md` bisa langsung pull/push tanpa working
tree kotor. Trigger: "selesai", user menyatakan terima kasih/done, atau
sebelum menutup jawaban akhir.

```mermaid
flowchart TD
    A([Sesi hampir selesai]) --> B[git status --short<br/>+ git diff --stat]
    B --> C{Ada perubahan<br/>belum di-commit?}
    C -- tidak --> Z([Lapor: working tree bersih])
    C -- ya --> D{Ada perubahan engine /<br/>template / data?}
    D -- ya --> E[Verifikasi: jalankan generator<br/>+ cek pypdf / preview]
    D -- tidak --> F
    E --> F[Pastikan tidak ada output/, preview/,<br/>.venv/ yang ikut ter-stage]
    F --> G[Tulis pesan Conventional Commit:<br/>type scope: ringkasan<br/>+ body daftar perubahan]
    G --> H[git add -A<br/>git commit -m pesan]
    H --> I{Commit sukses?}
    I -- tidak --> J[Perbaiki masalah<br/>mis. pre-commit hook]
    J --> G
    I -- ya --> K([Lapor daftar perubahan<br/>+ hash commit; TIDAK push])
```

## 1. Lihat semua perubahan
```bash
git status --short
git diff --stat
```
Kalau tidak ada perubahan → lapor "working tree bersih, tidak ada commit",
selesai.

## 2. Verifikasi sebelum commit
Kalau yang berubah adalah kode/data/template:
```bash
.venv/bin/python data/template-surat/generate.py
.venv/bin/python data/ad-art/generate.py
.venv/bin/python -c "
from pypdf import PdfReader
for f in ['data/template-surat/output/001-SWCS-X-2025.pdf',
          'data/ad-art/output/001-AD-SWCS-I-2026.pdf']:
    print(f, len(PdfReader(f).pages), 'hal')"
```
Cek juga geometri/layout bila perubahan menyentuh kop, margin, atau header
(render PNG via `qlmanage -t -o preview`).

Kalau perubahan tadi menambah/mengubah dokumen hasil generate, perbarui juga
katalog di `README.md` (judul "SWCS Document"; selalu di-update) sebelum
commit. Tabel "Surat" wajib tetap ada walau belum ada surat (baris
placeholder "Belum ada surat"); output `data/template-surat/` tidak
dicantumkan.

## 3. Pastikan yang di-stage hanya sumber
Yang boleh di-commit: `engine/`, `data/<dokumen>/*` **kecuali** `output/`,
`assets/`, `.agents/`, `.github/`, `AGENTS.md`, `README.md`, `.gitignore`,
`requirements.txt`, `data/database.json`.
Yang tidak boleh: `data/*/output/`, `preview/`, `.venv/`, `__pycache__/`
(seharusnya sudah di-ignore `.gitignore` — cek `git status`).

## 4. Commit dengan Conventional Commits
Format: `<type>(<scope>): <ringkasan ≤ 72 karakter>`, body berisi daftar
perubahan (bullet) dan alasan singkat.

- `type`: `feat` (dokumen/fitur baru) · `fix` · `docs` · `refactor` · `chore` ·
  `style` · `test`. Breaking change: `feat!:` / `fix!:` + `BREAKING CHANGE:` di body.
- `scope`: `template-surat`, `ad-art`, `engine`, `assets`, `docs`, `agents`,
  `release`, atau nama dokumen.
- Badan commit wajib mencatat **apa saja yang berubah** per file/folder supaya
  catatan perubahan di chat dan GitHub Release konsisten.

Contoh:
```bash
git add -A
git commit -m "feat(template-surat): penomoran otomatis lewat database.json" \
  -m "- surat.json: tambah id, hapus nomor manual
- generate.py: resolve_nomor + simpan data/database.json
- AGENTS.md/README: aturan penomoran dan folder"
```

## 5. Setelah commit
- **Jangan push** di workflow ini. Push + tag + release dikerjakan oleh
  `.agents/workflows/update-release.md` saat user minta rilis.
- Laporkan ke user: daftar perubahan ringkas (apa, file mana), hash commit,
  dan status verifikasi (apa yang dijalankan, apa yang dilewati).
- Kalau user memang minta "update release"/"silahkan di release"/"save surat",
  lanjutkan langsung ke `.agents/workflows/update-release.md`.
