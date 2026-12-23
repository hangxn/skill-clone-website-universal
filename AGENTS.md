# Petunjuk untuk Agent AI

Repo ini berisi skill **website-cloner**: clone tampilan website + semua
aset sisi klien (HTML/CSS/JS/gambar/font/video) jadi salinan offline
terverifikasi, untuk backup/migrasi/arsip/belajar.

## Cara memakai

1. Baca `skills/website-cloner/SKILL.md` secara utuh sebelum bekerja,
   lalu ikuti isinya (termasuk gerbang izinnya). Path di dalam SKILL.md
   relatif terhadap folder `skills/website-cloner/`.
2. Script inti: `skills/website-cloner/scripts/clone.py` dan
   `verifikasi.py` (Python 3.9+, stdlib saja).
3. Panduan mendalam ada di `skills/website-cloner/references/`
   (strategi, SPA/render, keamanan-izin-hak-cipta, troubleshooting,
   verifikasi visual). Muat hanya yang relevan.

## Memasang ke agent lain

`python3 pasang.py --help`. Tanpa opsi: memasang ke `~/.agents/skills`
(Codex, Cursor, Gemini CLI, OpenCode, Copilot) dan `~/.claude/skills`
(Claude Code). `--semua`, `--agent <nama>`, `--proyek .`, `--paket-chat`
untuk ChatGPT/Gemini web/Claude.ai.

## Aturan penting

- Clone hanya situs milik user, berizin tertulis, berlisensi terbuka,
  atau belajar lokal. Tolak phishing, bypass login/paywall/CAPTCHA,
  panen kredensial/data pribadi, publikasi ulang karya orang lain.
- Backend/database/login/pembayaran/realtime tidak bisa di-clone dari
  sisi klien; sampaikan jujur, jangan klaim "100% sama persis".
- Hormati robots.txt (default script). `--ignore-robots` hanya bersama
  `--i-own-this-site` untuk situs user sendiri.
- Selalu verifikasi: `verifikasi.py` + screenshot banding asli vs clone,
  dan laporkan kegagalan/referensi eksternal apa adanya.
