# Workflow: update-release

Alur membuat rilis baru di GitHub **langsung dari lokal** memakai `gh` CLI
(tanpa GitHub Action, tanpa `GITHUB_TOKEN`/secret — cukup login `gh auth login`
milik user). Dijalankan ketika user menulis salah satu trigger berikut (atau
maksud serupa): **"update release"**, **"silahkan di release"**, **"save
surat"**, **"rilis"**, **"push rilis"**.

Ringkasnya: commit → pull → **audit perubahan yang masuk (cek ulang penomoran
surat & dokumen, revisi bila bentrok)** → tentukan versi semver dari commit →
push `main` → buat & push tag → kumpulkan PDF (kecuali output template-surat) →
`gh release create`.

```mermaid
flowchart TD
    A([Trigger: update release /<br/>silahkan di release / save surat]) --> B{Working tree<br/>bersih?}
    B -- tidak --> C[Commit dulu<br/>lihat commit-on-finish.md]
    C --> D
    B -- ya --> D[git pull --rebase origin main]
    D --> D2[Audit perubahan masuk:<br/>cek database.json, generate<br/>ulang, cek pypdf/preview]
    D2 --> D3{Nomor/urut bentrok atau<br/>engine/template berubah?}
    D3 -- ya --> D4["Revisi + commit fix(...)<br/>generate ulang + verifikasi"]
    D3 -- tidak --> E{Ada perubahan<br/>sejak tag terakhir?}
    D4 --> E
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
Catat posisi HEAD dulu supaya perubahan yang masuk bisa diaudit:
```bash
OLD=$(git rev-parse --short HEAD)
git pull --rebase origin main
```
Selesaikan konflik bila ada (jangan `--force`). Pastikan remote `origin` ada:
```bash
git remote -v   # harus https://github.com/swcs-lab/document.git
```
`gh auth status` harus login (dipakai untuk push HTTPS dan `gh release`).

## 3. Audit perubahan yang masuk setelah pull (WAJIB)

Commit dari teman bisa menambah surat, dokumen, atau nomor yang bentrok dengan
milik kita. Jangan langsung tag sebelum memeriksa ulang.

```bash
git log --oneline "$OLD"..HEAD
git diff --stat "$OLD"..HEAD
git diff "$OLD"..HEAD -- data/database.json data/template-surat/ engine/
```

### 3a. Cek ulang penomoran surat
```bash
.venv/bin/python - <<'PY'
import collections, json, sys
db = json.load(open("data/database.json"))["surat"]
letters = {l["id"] for l in json.load(open("data/template-surat/surat.json"))}
dup_nomor = [n for n, c in collections.Counter(e["nomor"] for e in db).items() if c > 1]
dup_id = [i for i, c in collections.Counter(e["id"] for e in db).items() if c > 1]
dup_urut = [k for k, c in collections.Counter((e["tahun"], e["urut"]) for e in db).items() if c > 1]
missing = sorted(letters - {e["id"] for e in db})
print("duplikat nomor:", dup_nomor)
print("duplikat id:", dup_id)
print("duplikat urut/tahun:", dup_urut)
print("terdaftar di data tapi belum di database:", missing)
sys.exit(1 if dup_nomor or dup_id or dup_urut else 0)
PY
```
Exit code 1 = ada bentrok → wajib revisi (bagian 3d).

### 3b. Regenerate & verifikasi ulang semua dokumen
```bash
.venv/bin/python data/template-surat/generate.py
.venv/bin/python data/ad-art/generate.py
```
Cek jumlah halaman/teks dengan pypdf dan render preview bila kop, margin,
header, cover, atau aset berubah (lihat `AGENTS.md` bagian verifikasi).

### 3c. Cek aturan struktur pada perubahan yang masuk
- Folder surat baru ikut penamaan `nomor_surat-nama_surat`; template surat di
  `data/template-surat/`; aset gambar di `assets/`.
- Dokumen non-surat baru punya `output/` dan tercatat di katalog `README.md`
  (output template-surat tidak masuk README).
- Data surat punya `id` unik, `tanggal` ISO, dan nomor tidak di-hardcode.

### 3d. Kalau ada yang bentrok/salah — REVISI dulu sebelum push/tag
- **Nomor bentrok** (mis. teman push surat dengan nomor/urut yang sama):
  pertahankan nomor yang sudah ter-push lebih dulu; surat yang belum terbit
  diberi urut berikutnya yang bebas — ubah `urut`, `nomor`, `berkas` di
  `data/database.json` untuk `id` tersebut, lalu jalankan
  `data/template-surat/generate.py` agar PDF-nya ikut benar.
- **Konflik `database.json`/`surat.json`**: gabungkan entri dari kedua sisi
  (`id` tidak boleh hilang dari database milik teman), lalu perbaiki urutan
  dengan aturan di atas. Jangan pakai nomor milik surat lain dan jangan
  menghapus riwayat nomor yang sudah terbit.
- **Perubahan engine/template dari teman**: baca diff-nya, pastikan masih
  sesuai `.agents/rules/do-n-dont.md`; kalau melanggar, revisi.
- Commit revisi dengan tipe yang jelas, mis.
  `fix(template-surat): urut ulang nomor setelah pull` atau `fix(engine): ...`;
  lalu generate + verifikasi lagi. Revisi ini ikut dihitung dalam analisa semver
  (minimal patch; naik bila ada feat/breaking dari commit yang masuk) dan
  dicatat di laporan rilis.

## 4. Tentukan versi (Semantic Versioning)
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

## 5. Perbarui katalog README, push branch, lalu tag
Kalau release ini menambah/mengubah dokumen hasil generate selain surat (AD/ART
berubah, halaman berubah), perbarui `README.md` (katalog output; output
template-surat tidak dicantumkan) dan commit dulu.

```bash
git push origin main
TAG=vX.Y.Z            # ganti sesuai hasil analisa
git tag -a "$TAG" -m "$TAG: <ringkasan singkat perubahan>"
git push origin "$TAG"
```
Jangan menimpa tag yang sudah ada (`git tag -f` dilarang) dan jangan push tag
sebelum `main` ter-push.

## 6. Kumpulkan artefak rilis (lokal)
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

## 7. Buat GitHub Release dengan `gh`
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

## 8. Verifikasi & laporan
```bash
gh release view "$TAG"
```
Kalau gagal: tampilkan error, perbaiki, lalu buat tag patch baru — jangan
menghapus/memindahkan tag yang sudah ter-push.

Laporan ke user harus memuat: versi lama → versi baru, alasan pemilihan level
semver (major/minor/patch) berdasarkan commit, daftar perubahan ringkas
(termasuk perubahan yang masuk dari pull dan revisi yang dilakukan), tag yang
dibuat, link release GitHub, dan daftar berkas yang dilampirkan.
Sebutkan juga bila ada langkah yang dilewati/gagal.
