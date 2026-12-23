# Petunjuk untuk Claude Code

Skill utama repo ini: **website-cloner** di `skills/website-cloner/`.
Baca `skills/website-cloner/SKILL.md` secara utuh sebelum meng-clone
website apa pun, dan ikuti gerbang izin di dalamnya (hanya situs milik
user/berizin/berlisensi terbuka/belajar lokal; tolak phishing dan bypass
login/paywall/CAPTCHA).

- Script: `skills/website-cloner/scripts/clone.py` (+ `verifikasi.py`),
  Python 3.9+ stdlib saja.
- Panduan: `skills/website-cloner/references/` (strategi, SPA/render,
  keamanan, troubleshooting, verifikasi visual).
- Pasang skill ini ke `~/.claude/skills`: `python3 pasang.py --agent claude`.
- Selalu verifikasi hasil (verifikasi.py + screenshot banding) dan laporkan
  batas backend/login/pembayaran dengan jujur.
