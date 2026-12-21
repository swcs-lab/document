# Workflow: update-release

Alur membuat rilis baru di GitHub **langsung dari lokal** memakai `gh` CLI
(tanpa GitHub Action, tanpa `GITHUB_TOKEN`/secret — cukup login `gh auth login`
milik user). Dijalankan ketika user menulis salah satu trigger berikut (atau
maksud serupa): **"update release"**, **"silahkan di release"**, **"save
surat"**, **"rilis"**, **"push rilis"**.

Ringkasnya: commit → pull → tentukan versi semver dari commit → push `main` →
buat & push tag → kumpulkan PDF (kecuali output template-surat) → `gh release
create`.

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
    H --> L[Update README katalog<br/>bila output berubah + commit]
    J --> L
    K --> L
    L --> M[git push origin main]
    M --> N[git tag -a vX.Y.Z<br/>+ git push origin vX.Y.Z]
    N --> O[Kumpulkan artefak PDF lokal:<br/>data/*/output/*.pdf<br/>kecuali template-surat]
    O --> P[gh release create vX.Y.Z<br/>--title --notes-file + artefak]
    P --> Q{Release muncul?}
    Q -- tidak --> R[Cek error gh / auth<br/>lapor gagal]
    Q -- ya --> S([Lapor versi lama→baru,<br/>alasan semver, daftar perubahan,<br/>link release + daftar lampiran])
```

## 1. Pastikan semua perubahan sudah tercatat
```bash
git status --short
```
Kalau masih ada perubahan belum di-commit → jalankan
`.agents/workflows/commit-on-finish.md` dulu. Pull tidak boleh membawa working
tree kotor.

## 2. Sinkronkan dengan remote
```bash
git pull --rebase origin main
```
Selesaikan konflik bila ada (jangan `--force`). Pastikan remote `origin` ada:
```bash
git remote -v   # harus https://github.com/swcs-lab/document.git
```
`gh auth status` harus login (dipakai untuk push HTTPS dan `gh release`).

## 3. Tentukan versi (Semantic Versioning)
Ambil tag terakhir dan commit sejak tag itu:
```bash
PREV=$(git describe --tags --abbrev=0 2>/dev/null || echo "")
git log --oneline ${PREV:+"$PREV.."}HEAD
```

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

## 4. Perbarui katalog README, push branch, lalu tag
Kalau release ini menambah/mengubah dokumen hasil generate (surat baru, AD/ART
berubah, halaman berubah), perbarui `README.md` (katalog output) dan commit dulu.

```bash
git push origin main
TAG=vX.Y.Z            # ganti sesuai hasil analisa
git tag -a "$TAG" -m "$TAG: <ringkasan singkat perubahan>"
git push origin "$TAG"
```
Jangan menimpa tag yang sudah ada (`git tag -f` dilarang) dan jangan push tag
sebelum `main` ter-push.

## 5. Kumpulkan artefak rilis (lokal)
Semua PDF hasil generate ikut dilampirkan **kecuali** output
`data/template-surat/` (hanya untuk verifikasi, tidak pernah diunggah). Nama
berkas diberi prefix folder supaya unik: `<nama-dokumen>--<nama-file>.pdf`.

```bash
ART_DIR=$(mktemp -d)
for dir in data/*/; do
  name=$(basename "$dir")
  [ "$name" = "template-surat" ] && continue
  [ -d "$dir/output" ] || continue
  for f in "$dir"/output/*.pdf; do
    [ -f "$f" ] || continue
    cp "$f" "$ART_DIR/${name}--$(basename "$f")"
  done
done
ls -la "$ART_DIR"
```
Pastikan dokumen sudah di-generate ulang (`data/ad-art/generate.py` dst.) agar
lampiran sesuai commit terbaru. Untuk menambah jenis dokumen baru, cukup taruh
di `data/<nama-dokumen>/` dengan `output/` — otomatis ikut terkumpul (kecuali
folder bernama `template-surat`).

## 6. Buat GitHub Release dengan `gh`
Catatan rilis dari commit sejak tag sebelumnya:

```bash
RELEASE_NOTES=$(mktemp)
PREV=$(git describe --tags --abbrev=0 "${TAG}^" 2>/dev/null || echo "")
{
  echo "## Perubahan"
  echo
  if [ -n "$PREV" ]; then
    git log --no-merges --pretty=format:"- %s (%h)" "$PREV..$TAG"
  else
    git log --no-merges --pretty=format:"- %s (%h)" "$TAG"
  fi
  echo
} > "$RELEASE_NOTES"
```

Buat release (kalau release untuk tag itu sudah ada → edit + unggah ulang aset):

```bash
# kompatibel bash 3 (macOS)
FILES=()
for f in "$ART_DIR"/*.pdf; do
  [ -f "$f" ] && FILES+=("$f")
done

if gh release view "$TAG" >/dev/null 2>&1; then
  gh release edit "$TAG" --title "$TAG" --notes-file "$RELEASE_NOTES"
  if [ ${#FILES[@]} -gt 0 ]; then
    gh release upload "$TAG" "${FILES[@]}" --clobber
  fi
elif [ ${#FILES[@]} -gt 0 ]; then
  gh release create "$TAG" "${FILES[@]}" \
    --title "$TAG" --notes-file "$RELEASE_NOTES" --verify-tag
else
  gh release create "$TAG" \
    --title "$TAG" --notes-file "$RELEASE_NOTES" --verify-tag
fi
rm -rf "$ART_DIR" "$RELEASE_NOTES"
```

## 7. Verifikasi & laporan
```bash
gh release view "$TAG"
```
Kalau gagal: tampilkan error, perbaiki, lalu buat tag patch baru — jangan
menghapus/memindahkan tag yang sudah ter-push.

Laporan ke user harus memuat: versi lama → versi baru, alasan pemilihan level
semver (major/minor/patch) berdasarkan commit, daftar perubahan ringkas, tag
yang dibuat, link release GitHub, dan daftar berkas yang dilampirkan.
Sebutkan juga bila ada langkah yang dilewati/gagal.
