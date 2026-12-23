# Strategi Clone Website: Pilih Alat yang Tepat

Tidak ada satu alat yang sempurna untuk semua situs. Panduan ini membantu
agent memilih, dan jujur soal batas masing-masing.

## Perbandingan

| Alat | Cara kerja | Kuat di | Lemah di |
|---|---|---|---|
| `scripts/clone.py` (skill ini) | Crawl same-host + discovery aset menyeluruh (srcset, lazy-load, CSS `@import`/`url()` rekursif, sourcemap, string aset JS, manifest, og:image), rewrite ke relatif lokal, laporan + verifikasi | Situs statis & server-rendered; hasil terstruktur seperti source asli; tanpa dependensi | SPA murni butuh render dulu (`--from-html`); string aset relatif di JS tidak ditulis ulang |
| `wget --mirror --convert-links --page-requisites` | Mirror rekursif klasik | Cepat, ada di mana-mana, bagus untuk situs statis sederhana | Melewatkan srcset/lazy-load/CSS modern/JS string; gagal total di SPA; nama file query-string berantakan; tanpa laporan |
| HTTrack | GUI mirror website | Pengguna non-teknis, update mirror berkala | Sama seperti wget untuk SPA; hasil sering penuh file sisa; sulit diautomasi agent |
| SingleFile (ekstensi browser) | Simpan satu halaman ter-render jadi 1 file HTML (aset di-inline base64) | Arsip visual satu halaman persis seperti terlihat, termasuk SPA | Satu file raksasa, bukan struktur source; tidak cocok untuk migrasi/rebuild; link antar halaman mati |
| Playwright/Puppeteer render + clone.py `--from-html` | Browser sungguhan me-render, DOM disimpan, aset diunduh+direwrite | SPA React/Vue/Angular, konten lazy-load | Butuh install browser; halaman hasil render bisa berisi state sesaat |
| Clean-room rebuild | Pelajari tampilan, bangun ulang dengan kode+aset sendiri | Hasil boleh dipublikasikan; bebas masalah hak cipta | Paling lama; bukan salinan persis |

## Kapan pakai yang mana

- **Backup/migrasi situs sendiri, redesign, pindah hosting** → `clone.py`
  (crawl penuh, `--sitemap` bila besar).
- **Landing page satu halaman** → `clone.py --single-page`.
- **SPA / dashboard / app** → render Playwright lalu `--from-html`
  (lihat `spa-dan-render.md`). Ingat: data dari API/login tidak ikut.
- **Arsip bukti tampilan satu halaman** → SingleFile atau screenshot +
  `clone.py --single-page --safe-archive`.
- **Mau tampilan mirip situs orang lain untuk dipublikasikan** →
  clean-room rebuild. Clone aset orang lain lalu publish = pelanggaran
  hak cipta, tolak jalur itu.
- **Situs statis kuno, agent tanpa Python** → wget mirror sebagai cadangan:

```bash
wget --mirror --convert-links --adjust-extension --page-requisites \
     --no-parent --wait=1 https://contoh.com/
```

## Menentukan situs itu SPA atau bukan

```bash
curl -s https://contoh.com/ | head -c 2000
```

Bila HTML awal berisi teks konten sungguhan → server-rendered/statis,
`clone.py` langsung. Bila isinya hanya `<div id="root"></div>` + bundle JS
dan teks "enable JavaScript" → SPA, render dulu. Situs hybrid (SSR +
hydration) biasanya cukup di-clone langsung.

## Clean-room rebuild (jalur aman hak cipta)

1. Screenshot + catat struktur: layout, hierarki visual, komponen,
   palet warna umum, tipografi (nama font boleh dicatat; file font
   berlisensi jangan disalin).
2. Tulis ulang HTML/CSS/JS dari nol dengan teks dan aset sendiri
   (gambar stok berlisensi, ikon open-source, copywriting sendiri).
3. Jangan menyalin teks, logo, foto, atau ilustrasi khas situs sumber.
4. Hasilnya "terinspirasi", bukan clone — dan itu yang boleh dipublish.

## Prinsip kesopanan crawl

- Hormati `robots.txt` (default script). `--ignore-robots` hanya untuk
  situs sendiri.
- Situs kecil: `--delay 0.5` sampai `1`, `--concurrency 4`.
- Mulai `--max-pages` kecil, naikkan setelah melihat laporan.
- Berhenti bila server membalas 429/403 berulang; jangan memutar
  User-Agent/IP untuk mengakali proteksi.
