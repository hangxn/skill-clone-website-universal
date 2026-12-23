# Changelog

Semua perubahan penting repo ini dicatat di sini. Format mengikuti
[Keep a Changelog](https://keepachangelog.com/id/1.1.0/), versi mengikuti
[Semantic Versioning](https://semver.org/lang/id/).

## [1.0.0] - 2026-12-23

### Ditambahkan

- Skill `website-cloner` format Agent Skills (SKILL.md + scripts +
  references), dokumentasi Bahasa Indonesia.
- `scripts/clone.py`: crawl same-host rekursif, discovery aset menyeluruh
  (srcset, lazy-load, CSS `@import`/`url()` rekursif, sourcemap, string
  aset JS, manifest, og:image, JSON-LD), aset eksternal ikut diunduh,
  rewrite referensi ke relatif lokal, hormati robots.txt, mode
  `--single-page`, `--sitemap`, `--safe-archive`, `--from-html` (SPA),
  `--zip`, laporan `LAPORAN-CLONE.md`/`clone-report.json`/
  `manifest-sha256.json`. Python stdlib saja.
- `scripts/verifikasi.py`: pemeriksa referensi lokal hasil clone.
- Installer universal `pasang.py`/`pasang.sh`/`pasang.ps1` untuk Claude
  Code, Codex, Gemini CLI, OpenCode, Cursor, Copilot, Antigravity,
  folder bersama `~/.agents/skills`, mode proyek, dan `--paket-chat`
  untuk ChatGPT/Gemini web/Claude.ai.
- Adapter `AGENTS.md`, `CLAUDE.md`, `GEMINI.md`,
  `.github/muse-instructions.md`, `.cursor/rules/website-cloner.mdc`,
  `adapters/`.
- Tes unittest dengan situs fixture lokal + CI GitHub Actions
  (Ubuntu/Windows, Python 3.11/3.12).
