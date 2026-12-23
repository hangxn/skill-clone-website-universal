# Skill Clone Website Universal

[![Lisensi: MIT](https://img.shields.io/badge/lisensi-MIT-blue.svg)](LICENSE)
[![Python 3.9+](https://img.shields.io/badge/python-3.9%2B-blue.svg)](https://www.python.org/)
[![Agent Skills](https://img.shields.io/badge/format-Agent%20Skills-green.svg)](skills/website-cloner/SKILL.md)
[![Tes](https://github.com/hangxn/skill-clone-website-universal/actions/workflows/test.yml/badge.svg)](https://github.com/hangxn/skill-clone-website-universal/actions/workflows/test.yml)

**Skill untuk agent AI mana pun** (Claude Code, Codex, Gemini CLI, OpenCode,
Cursor, GitHub Copilot, Antigravity, ChatGPT, Gemini web, Claude.ai) yang
meng-clone tampilan website secara **full source sisi klien** — HTML, CSS,
JavaScript, gambar, font, video, dan semua aset di dalamnya — menjadi
salinan offline yang benar-benar bisa dibuka, lengkap dengan laporan dan
verifikasi link.

> Dibuat untuk backup, migrasi, arsip, dan belajar dari situs **milikmu
> sendiri** atau yang kamu punya izinnya. Bukan untuk phishing, bypass
> login/paywall, atau mempublikasikan ulang karya orang lain.

## Fitur

- **Discovery aset menyeluruh**: stylesheet, script, `img` src + `srcset` +
  lazy-load `data-src`, `picture/source`, video/audio/poster, iframe
  same-host, meta `og:image`, JSON-LD, `<base href>`, inline style, CSS
  `@import` + `url()` rekursif, sourcemap, string aset di JavaScript,
  `manifest.json` icons, favicon.
- **Crawl halaman same-host** rekursif dengan batas kedalaman/jumlah,
  opsi `--sitemap`, atau `--single-page` untuk landing page.
- **Aset eksternal (CDN/font/gambar host lain) ikut diunduh** secara
  default agar offline penuh; `--same-host-only` untuk mematikan.
- **Rewrite referensi** HTML/CSS/JS/manifest ke path relatif lokal; link
  halaman yang tidak ikut ter-clone tetap menunjuk aslinya.
- **SPA/JS-rendered**: render dulu dengan Playwright/Puppeteer, lalu
  `--from-html` (panduan langkah persis di dalam skill).
- **Sopan & aman**: menghormati `robots.txt`, jeda antar request,
  retry+backoff, batas ukuran file/total, unduh paralel terkendali.
- **Mode arsip aman** `--safe-archive`: form dinonaktifkan, pelacak
  (Analytics/GTM/Meta Pixel/Hotjar/Clarity/dll) dibuang, meta `noindex`.
- **Laporan jujur**: `LAPORAN-CLONE.md` + `clone-report.json` (halaman,
  aset per tipe, kegagalan, referensi eksternal tersisa, pelacak, form)
  dan `manifest-sha256.json`.
- **Verifikasi**: `verifikasi.py` memastikan semua referensi lokal utuh.
- **Tanpa dependensi**: Python 3.9+ standard library saja, tanpa
  `pip install`. Jalan di Windows/macOS/Linux.

## Install ke agent AI

Butuh Python 3.9+. Clone repo ini, lalu:

```bash
git clone https://github.com/hangxn/skill-clone-website-universal.git
cd skill-clone-website-universal
python3 pasang.py            # universal: ~/.agents/skills + ~/.claude/skills
```

| Agent | Perintah | Folder tujuan |
|---|---|---|
| Semua (universal) | `python3 pasang.py` | `~/.agents/skills` + `~/.claude/skills` |
| Claude Code | `python3 pasang.py --agent claude` | `~/.claude/skills` |
| Codex | `python3 pasang.py --agent codex` | `~/.agents/skills` |
| Gemini CLI | `python3 pasang.py --agent gemini` | `~/.gemini/skills` |
| OpenCode | `python3 pasang.py --agent opencode` | `~/.config/opencode/skills` |
| Cursor | `python3 pasang.py --agent cursor` | `~/.cursor/skills` |
| GitHub Copilot | `python3 pasang.py --agent copilot` | `~/.copilot/skills` |
| Antigravity | `python3 pasang.py --agent antigravity` | `~/.gemini/config/skills` |
| Semua folder native | `python3 pasang.py --semua` | semua di atas |
| Per proyek | `python3 pasang.py --proyek .` | `.agents/skills` + `.claude/skills` di proyek |
| ChatGPT/Gemini web/Claude.ai | `python3 pasang.py --paket-chat` | bundle prompt `.txt` untuk ditempel/diunggah |

Di Windows pakai `py pasang.py`, atau `.\pasang.ps1`; di macOS/Linux bisa
juga `./pasang.sh`. Opsi lain: `--timpa` (update), `--daftar`, `--cek`.
Setelah install, buka ulang agent kamu.

## Cara pakai lewat agent

Cukup minta dengan bahasa biasa, agent akan memilih skill ini:

> "Clone website saya https://contoh.com jadi salinan offline lengkap
> dengan asetnya, buat backup sebelum redesign."

> "Download landing page ini satu halaman saja, arsip aman tanpa pelacak."

> "Situs saya SPA React, clone tampilannya pakai render browser dulu."

Atau panggil langsung: `/website-cloner` (Claude Code/Cursor/Gemini),
`$website-cloner` (Codex).

## Cara pakai langsung (CLI)

```bash
# Clone situs + asetnya
python3 skills/website-cloner/scripts/clone.py https://contoh.com/ -o hasil-clone

# Satu halaman, arsip aman, sekalian zip
python3 skills/website-cloner/scripts/clone.py https://contoh.com/landing \
    -o hasil --single-page --safe-archive --zip

# SPA: dari HTML hasil render browser
python3 skills/website-cloner/scripts/clone.py --from-html render.html \
    --base-url https://contoh.com/ -o hasil

# Verifikasi hasil clone
python3 skills/website-cloner/scripts/verifikasi.py hasil-clone

# Buka hasilnya (disarankan lewat server lokal)
python3 -m http.server -d hasil-clone 8000   # lalu buka http://localhost:8000
```

Opsi lengkap: `python3 skills/website-cloner/scripts/clone.py --help`.

## Struktur output

```text
hasil-clone/
  index.html              halaman awal, referensi sudah relatif lokal
  tentang/index.html      halaman lain, struktur direktori dipertahankan
  css/  js/  img/  fonts/ aset host utama
  _eksternal/<host>/...   aset CDN/host lain
  LAPORAN-CLONE.md        laporan manusia (Bahasa Indonesia)
  clone-report.json       laporan mesin
  manifest-sha256.json    hash SHA-256 tiap file
```

## Batasan jujur

Skill ini menyalin **sisi klien** — semua yang dikirim ke browser. Yang
**tidak** bisa di-clone dari sisi klien, oleh alat apa pun: backend/server
code, database, sistem login dan sesi, pembayaran/checkout sungguhan, API
privat, fitur realtime, dan halaman di balik login/paywall. Form hasil
clone tetap menunjuk server asli (atau dinonaktifkan di `--safe-archive`).
String aset relatif di dalam JavaScript tidak ditulis ulang (basis
resolusinya halaman, bukan file JS) walau asetnya tetap diunduh — tercatat
di laporan. Jadi klaimnya bukan "100% sempurna", melainkan: tampilan +
aset sisi klien ter-clone, terverifikasi link lokalnya, dan sisanya
dilaporkan apa adanya.

## Keamanan & hak cipta

Pakai hanya untuk situs milikmu, berizin tertulis, berlisensi terbuka,
atau belajar lokal. Dilarang untuk phishing, bypass login/paywall/CAPTCHA,
panen kredensial/data pribadi, dan publikasi ulang karya orang lain.
`robots.txt` dihormati secara default; `--ignore-robots` hanya bisa
digabung `--i-own-this-site`. Detail di
[`references/keamanan-izin-hak-cipta.md`](skills/website-cloner/references/keamanan-izin-hak-cipta.md).

## Struktur repo

```text
pasang.py / pasang.sh / pasang.ps1   installer universal
skills/website-cloner/
  SKILL.md                           instruksi skill (format Agent Skills)
  scripts/clone.py                   crawler + pengunduh + penulis ulang
  scripts/verifikasi.py              pemeriksa referensi lokal
  references/                        5 panduan (strategi, SPA, keamanan,
                                     troubleshooting, verifikasi visual)
adapters/                            panduan ChatGPT & Gemini web/Claude.ai
tests/test_clone.py                  tes unittest (fixture lokal, tanpa internet)
```

Adapter per agent juga tersedia: `AGENTS.md`, `CLAUDE.md`, `GEMINI.md`,
`.github/muse-instructions.md`, `.cursor/rules/website-cloner.mdc`.

## Tes

```bash
python3 -m unittest discover -s tests -v
```

Tes membangun situs fixture lokal (2 halaman, CSS berantai, JS, srcset,
aset ber-query, form, pelacak dummy, manifest, favicon) dan memverifikasi
clone + arsip aman + single-page + installer, tanpa akses internet.

## Lisensi

MIT © 2026 hangxn. Lihat [LICENSE](LICENSE). Lisensi ini untuk skill dan
script-nya; aset situs yang kamu clone tetap milik pemiliknya.
