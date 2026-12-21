# Workflow: update-release

Alur membuat rilis baru di GitHub. Dijalankan ketika user menulis salah satu
trigger berikut (atau maksud serupa): **"update release"**, **"silahkan di
release"**, **"save surat"**, **"rilis"**, **"push rilis"**.

Ringkasnya: commit → pull → tentukan versi semver dari commit → push branch →
buat & push tag → GitHub Action `.github/workflows/update-release.yml` membuat
GitHub Release dari tag itu.

```mermaid
flowchart TD
    A([Trigger: update release /<br/>silahkan di release / save surat]) --> B{Working tree<br/>bersih?}
    B -- tidak --> C[Commit dulu<br/>lihat commit-on-finish.md]
    C --> D
    B -- ya --> D[git pull --rebase origin main]
    D --> E{Ada perubahan<br/>sejak tag terakhir?}
    E -- tidak --> Z([Lapor: tidak ada perubahan,<br/>tidak buat tag])
    E -- ya --> F[Analisa commit<br/>sejak tag terakhir]
    F --> G{Breaking change /<br/>skema tak kompatibel?}
    G -- ya --> H[MAJOR: naikkan X<br/>vX+1.0.0]
    G -- tidak --> I{Ada feat baru<br/>dokumen/fitur?}
    I -- ya --> J[MINOR: naikkan Y<br/>vX.Y+1.0]
    I -- tidak --> K[PATCH: naikkan Z<br/>vX.Y.Z+1]
    H --> L[git push origin main]
    J --> L
    K --> L
    L --> M[git tag -a vX.Y.Z<br/>+ git push origin vX.Y.Z]
    M --> N[GitHub Action update-release.yml<br/>verify generate → buat Release + notes]
    N --> O{Release muncul?}
    O -- tidak --> P[Cek Actions log<br/>gh run list]
    P --> Q([Lapor gagal + log])
    O -- ya --> R([Lapor versi lama→baru,<br/>alasan semver, daftar perubahan,<br/>link release])
```

## 1. Pastikan semua perubahan sudah tercatat
```bash
git status --short
```
Kalau masih ada perubahan belum di-commit → jalankan workflow
`.agents/workflows/commit-on-finish.md` dulu. Pull tidak boleh membawa working
tree kotor.

## 2. Sinkronkan dengan remote
```bash
git pull --rebase origin main
```
Selesaikan konflik bila ada (jangan `--force`). Pastikan remote `origin` ada;
kalau belum: `git remote add origin <url-repo>`.

## 3. Tentukan versi (Semantic Versioning)
Ambil tag terakhir dan commit sejak tag itu:
```bash
PREV=$(git describe --tags --abbrev=0 2>/dev/null || echo "")
git log --oneline ${PREV:+"$PREV.."}HEAD
```

Aturan analisa (Conventional Commits + dampak ke data/engine):

Panduan visual semver: `assets/semantic-version.webp` (Major = breaking
change/rebrand/feature set baru; Minor = perubahan non-breaking yang berarti,
fitur/komponen baru; Patch = perbaikan kecil/edit elemen yang sudah ada).

| Perubahan | Versi |
|-----------|-------|
| Breaking: ada `!` / `BREAKING CHANGE:` di commit; skema `config.json`/`*.json` jadi tidak kompatibel (field wajib baru, rename/hapus field); folder template dipindah/di-rename; format nomor surat berubah sehingga database lama tidak cocok; API `engine` dihapus/di-ubah tak kompatibel | **MAJOR** `vX+1.0.0` |
| `feat`: jenis dokumen baru (mis. AD/ART, invoice), template surat baru, fitur engine baru yang kompatibel (mis. `cover_first`, `database.json`, penomoran otomatis), aset/logo baru | **MINOR** `vX.Y+1.0` |
| `fix` / `docs` / `refactor` / `perf` / `style` / `chore`: perbaikan teks, layout, penomoran, dokumentasi, tanpa perilaku/kapabilitas baru | **PATCH** `vX.Y.Z+1` |

- Ragu antara minor dan patch? **Minor** kalau ada dokumen/kapabilitas/perilaku
  baru yang terlihat user; **patch** kalau hanya memperbaiki yang sudah ada.
- Beberapa commit bercampur → ambil level tertinggi.
- Belum ada tag sama sekali → rilis pertama `v0.1.0` (atau `v1.0.0` bila sudah
  dianggap stabil; sebutkan alasannya di laporan).
- Tidak ada perubahan sejak tag terakhir → jangan buat tag, lapor saja.

### Sebelum push: perbarui katalog README
Kalau release ini menambah/mengubah dokumen hasil generate (surat baru, AD/ART
berubah, halaman berubah), perbarui `README.md` (katalog output) dan commit
dulu sebelum push.

## 4. Push branch lalu tag
```bash
git push origin main
TAG=vX.Y.Z            # ganti sesuai hasil analisa
git tag -a "$TAG" -m "$TAG: <ringkasan singkat perubahan>"
git push origin "$TAG"
```
Jangan menimpa tag yang sudah ada (`git tag -f` dilarang) dan jangan push tag
sebelum `main` ter-push.

## 5. GitHub Action membuat Release
Tag `v*.*.*` yang di-push memicu `.github/workflows/update-release.yml`:
validasi semver → install `requirements.txt` → generate semua dokumen sebagai
verifikasi → **kumpulkan artefak rilis** → susun catatan rilis dari commit
sejak tag sebelumnya → buat (atau perbarui) GitHub Release.

Artefak yang dilampirkan ke Release (`gh release create ... <files>`): semua
PDF hasil generate dari seluruh folder dokumen di `data/` **kecuali**
`data/template-surat/output/` (output template surat tidak pernah diunggah —
hanya dipakai verifikasi). Nama berkas di release diberi prefix folder supaya
unik: `<nama-dokumen>--<nama-file>.pdf`, mis. `ad-art--ad-art.pdf`. Kalau
release sudah ada, aset diunggah ulang dengan `--clobber`. Untuk menambah
jenis dokumen baru, cukup taruh di `data/<nama-dokumen>/` dengan `output/` —
otomatis ikut terunggah (kecuali folder bernama `template-surat`).

Pantau:
```bash
gh run list --workflow=update-release --limit 1
gh release view "$TAG"
```
Kalau gagal: tampilkan log (`gh run view <id> --log-failed`), perbaiki, lalu
buat tag patch baru — jangan menghapus/memindahkan tag yang sudah ter-push.

## 6. Laporan ke user
Sertakan: versi lama → versi baru, alasan pemilihan level semver (major/minor/
patch) berdasarkan commit, daftar perubahan ringkas, tag yang dibuat, dan link
release GitHub. Sebutkan juga bila ada langkah yang dilewati/gagal.
