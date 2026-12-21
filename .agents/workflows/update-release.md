# Workflow: update-release

Alur membuat rilis baru di GitHub **langsung dari lokal** memakai `gh` CLI
(tanpa GitHub Action, tanpa `GITHUB_TOKEN`/secret — cukup login `gh auth login`
milik user). Dijalankan ketika user menulis salah satu trigger berikut (atau
maksud serupa): **"update release"**, **"silahkan di release"**, **"save
surat"**, **"rilis"**, **"push rilis"**.

Ringkasnya: commit → pull → **audit perubahan yang masuk (ada/tidak commit baru
dari remote → cek ulang penomoran/dokumen sesuai jenis perubahannya → revisi
bila bentrok)** → tentukan versi semver dari commit → push `main` → buat & push
tag → kumpulkan PDF (kecuali output template-surat) → `gh release create`.

```mermaid
flowchart TD
    A([Trigger: update release /<br/>silahkan di release / save surat]) --> B{Working tree<br/>bersih?}
    B -- tidak --> C[Commit dulu<br/>lihat commit-on-finish.md]
    C --> D
    B -- ya --> D[git pull --rebase origin main]
    D --> N1{Ada commit baru<br/>dari remote?}
    N1 -- tidak --> N2[Lanjut: generate ulang +<br/>verifikasi lokal]
    N1 -- ya --> N3["Lihat perubahan masuk:<br/>git log/diff OLD..HEAD"]
    N3 --> N4{Apa yang berubah?}
    N4 -->|"data/database.json<br/>atau surat.json"| N5["Cek bentrok nomor/urut/id<br/>+ surat belum bernomor"]
    N4 -->|"engine/ atau<br/>template-surat"| N6["Baca diff + cek do-n-dont<br/>+ generate & preview"]
    N4 -->|"dokumen non-surat<br/>ad-art/invoice/dll"| N7["Regenerate + cek halaman<br/>+ update README katalog"]
    N4 -->|"assets/ atau docs<br/>atau .agents/.github"| N8["Cek path aset & rujukan<br/>+ konsistensi docs/aturan"]
    N5 --> N9{Ada bentrok atau<br/>pelanggaran aturan?}
    N6 --> N9
    N7 --> N9
    N8 --> N9
    N9 -- ya --> N10["Revisi + commit fix(...)<br/>generate ulang + verifikasi"]
    N9 -- tidak --> N11[Generate ulang semua dokumen<br/>+ cek pypdf/preview]
    N10 --> N11
    N2 --> E
    N11 --> E{Ada perubahan<br/>sejak tag terakhir?}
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
    M --> Q2[git tag -a vX.Y.Z<br/>+ git push origin vX.Y.Z]
    Q2 --> O["Kumpulkan artefak PDF lokal:<br/>data/*/output/*.pdf<br/>kecuali template-surat"]
    O --> P["gh release create vX.Y.Z<br/>--title --notes-file + artefak"]
    P --> Q{Release muncul?}
    Q -- tidak --> R[Cek error gh / auth<br/>lapor gagal]
    Q -- ya --> S(["Lapor versi lama→baru,<br/>alasan semver, daftar perubahan,<br/>link release + daftar lampiran"])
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

## 3. Audit setelah pull (WAJIB)

### 3a. Apakah ada commit baru dari remote?
```bash
git log --oneline "$OLD"..HEAD
git diff --stat "$OLD"..HEAD
```
- **Tidak ada commit baru** (`"$OLD"..HEAD` kosong): tidak ada yang perlu
  direvisi dari sisi orang lain — tetap jalankan generate ulang + verifikasi
  lokal (3d) supaya yakin repo tetap sehat, lalu langsung ke langkah 4.
- **Ada commit baru**: catat daftar file yang berubah (`git diff --name-only
  "$OLD"..HEAD`) lalu audit sesuai jenis file di 3b. Rinciannya:

| File/folder yang berubah | Yang dicek | Revisi bila |
|--------------------------|-------------|--------------|
| `data/database.json`, `data/template-surat/surat.json` | penomoran: duplikat nomor/id/urut, surat di data belum punya entri, format nomor sesuai `kode_surat`/bulan/tahun | bentrok urut/nomor → 3e |
| `engine/`, `data/template-surat/generate.py`, `data/*/generate.py` | baca diff, cek `.agents/rules/do-n-dont.md`, generate + pypdf, preview kop/cover bila menyentuh layout | API/data tidak kompatibel atau melanggar aturan → 3e; catat dampak semver |
| dokumen non-surat (`data/ad-art/`, dst.) | regenerate, cek jumlah halaman/teks, perbarui katalog `README.md` (bukan surat), pastikan folder benar | katalog/berkas tidak konsisten → 3e |
| `assets/`, `data/*/config.json` | file yang dirujuk ada & path relatif benar (`../../assets/...`), raster PNG bila SVG baru | rujukan putus → 3e |
| `AGENTS.md`, `README.md`, `.agents/`, `.github/` | konsistensi aturan/docs dengan isi repo; README tetap katalog non-surat tanpa template-surat | aturan bertentangan → 3e |

Perintah cepat melihat commit dan file:
```bash
git log --oneline --stat "$OLD"..HEAD
```

### 3b. Cek ulang penomoran surat (selalu, walau tidak ada commit baru)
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
Exit code 1 = ada bentrok → wajib revisi (3e).

### 3c. Cek aturan struktur pada perubahan yang masuk
- Folder surat baru ikut penamaan `<nomor_surat>-<nama_surat>`; template surat
  di `data/template-surat/`; aset gambar di `assets/`.
- Dokumen non-surat baru punya `output/` dan tercatat di katalog `README.md`;
  tabel "Surat" tetap ada walau kosong (placeholder "Belum ada surat"), dan
  output `template-surat` tidak dicantumkan di tabel itu.
- Data surat punya `id` unik, `tanggal` ISO, dan nomor tidak di-hardcode.

### 3d. Regenerate & verifikasi ulang semua dokumen
```bash
.venv/bin/python data/template-surat/generate.py
.venv/bin/python data/ad-art/generate.py
```
Cek jumlah halaman/teks dengan pypdf dan render preview bila kop, margin,
header, cover, atau aset berubah (lihat `AGENTS.md` bagian verifikasi).

### 3e. Kalau ada yang bentrok/salah — REVISI dulu sebelum push/tag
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
- **README/docs**: perbarui bila perubahan masuk menambah/mengubah katalog atau
  membuat aturan lama tidak berlaku.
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
