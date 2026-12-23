#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Installer universal skill `website-cloner`.

Memasang skill dari folder `skills/website-cloner/` di repo ini ke folder
skill milik agent AI kamu, dalam format standar Agent Skills (folder
kebab-case berisi SKILL.md + scripts/ + references/), supaya dikenali
Claude Code, Codex, Gemini CLI, OpenCode, Cursor, GitHub Copilot,
Antigravity, dan agent lain yang membaca SKILL.md.

Contoh:
  python3 pasang.py                       # universal: ~/.agents + ~/.claude
  python3 pasang.py --semua               # semua folder native tiap agent
  python3 pasang.py --agent opencode      # hanya OpenCode
  python3 pasang.py --agent claude,codex  # Claude Code + Codex
  python3 pasang.py --proyek .            # pasang ke proyek saat ini
  python3 pasang.py --timpa               # timpa yang sudah ada (update)
  python3 pasang.py --daftar              # tampilkan info skill
  python3 pasang.py --cek                 # cek di mana skill sudah terpasang
  python3 pasang.py --paket-chat          # bundle prompt untuk ChatGPT /
                                          # Gemini web / Claude.ai (tanpa script)

Hanya Python standard library, jalan di Windows/macOS/Linux.
"""
import argparse
import pathlib
import shutil
import sys

ROOT = pathlib.Path(__file__).resolve().parent
SUMBER_SKILL = ROOT / "skills" / "website-cloner"
NAMA_SKILL = "website-cloner"
HOME = pathlib.Path.home()

# Folder global (untuk semua proyek) tiap agent.
GLOBAL = {
    "claude": HOME / ".claude/skills",
    "codex": HOME / ".agents/skills",
    "gemini": HOME / ".gemini/skills",
    "opencode": HOME / ".config/opencode/skills",
    "cursor": HOME / ".cursor/skills",
    "copilot": HOME / ".copilot/skills",
    "antigravity": HOME / ".gemini/config/skills",
    # Folder bersama yang dibaca Codex, Cursor, Gemini, OpenCode, Copilot:
    "agents": HOME / ".agents/skills",
}
# Folder di dalam proyek (relatif terhadap root proyek).
PROYEK = {
    "claude": ".claude/skills",
    "codex": ".agents/skills",
    "gemini": ".gemini/skills",
    "opencode": ".opencode/skills",
    "cursor": ".cursor/skills",
    "copilot": ".github/skills",
    "antigravity": ".agents/skills",
    "agents": ".agents/skills",
}


def pasang_ke(tujuan_root, timpa):
    tujuan = tujuan_root / NAMA_SKILL
    if tujuan.exists():
        if not timpa:
            return "lewati (sudah ada, pakai --timpa untuk update)"
        shutil.rmtree(tujuan)
    tujuan.mkdir(parents=True)
    for p in sorted(SUMBER_SKILL.rglob("*")):
        if p.is_dir() or "__pycache__" in p.parts:
            continue
        q = tujuan / p.relative_to(SUMBER_SKILL)
        q.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(p, q)
    return "terpasang"


def buat_paket_chat(keluar):
    """Satu file .txt berisi instruksi + referensi + source script.

    Agent chat (ChatGPT, Gemini web, Claude.ai) tidak bisa menjalankan
    script langsung; bundle ini bisa ditempel sebagai instruksi atau
    diunggah sebagai knowledge proyek, dan agent bisa membuat ulang
    clone.py dari source yang disertakan bila punya akses terminal.
    """
    keluar.mkdir(parents=True, exist_ok=True)
    bagian = [
        "# Paket Skill: website-cloner",
        "",
        "Cara pakai: tempel seluruh isi file ini sebagai instruksi di awal",
        "chat, atau unggah sebagai knowledge/instruksi proyek (Custom GPT,",
        "Projects, Gemini Gems, dan sejenisnya), lalu sampaikan tugasmu,",
        "misalnya: \"Clone website saya https://contoh.com jadi salinan",
        "offline lengkap dengan asetnya.\"",
        "",
        "Catatan: agent chat tanpa terminal tidak bisa mengunduh website",
        "sendiri; ia akan memandumu menjalankan clone.py (source lengkap",
        "disertakan di bawah) di komputermu, atau menuliskan ulang file-nya.",
        "",
        "=" * 72,
        "## SKILL.md",
        "=" * 72,
        "",
        (SUMBER_SKILL / "SKILL.md").read_text(encoding="utf-8"),
    ]
    for ref in sorted((SUMBER_SKILL / "references").glob("*.md")):
        bagian += ["", "=" * 72, "## references/" + ref.name, "=" * 72, "",
                   ref.read_text(encoding="utf-8")]
    for skrip in ("clone.py", "verifikasi.py"):
        bagian += ["", "=" * 72, "## scripts/" + skrip, "=" * 72, "",
                   "```python",
                   (SUMBER_SKILL / "scripts" / skrip).read_text(
                       encoding="utf-8"),
                   "```"]
    tujuan = keluar / "website-cloner-paket-chat.txt"
    tujuan.write_text("\n".join(bagian), encoding="utf-8")
    print("Paket chat dibuat: %s (%.0f KB)"
          % (tujuan, tujuan.stat().st_size / 1024))
    return tujuan


def main(argv=None):
    ap = argparse.ArgumentParser(
        description="Pasang skill website-cloner ke agent AI kamu.")
    ap.add_argument("--agent", default="",
                    help="claude,codex,gemini,opencode,cursor,copilot,"
                         "antigravity,agents (pisah koma)")
    ap.add_argument("--semua", action="store_true",
                    help="pasang ke semua folder native tiap agent")
    ap.add_argument("--proyek", nargs="?", const=".", default=None,
                    help="pasang ke folder proyek (default: folder saat ini)")
    ap.add_argument("--tujuan", default="",
                    help="folder tujuan khusus (folder skill akan dibuat "
                         "di dalamnya)")
    ap.add_argument("--timpa", action="store_true",
                    help="timpa skill yang sudah ada (update)")
    ap.add_argument("--daftar", action="store_true",
                    help="tampilkan info skill lalu keluar")
    ap.add_argument("--cek", action="store_true",
                    help="cek folder agent mana yang sudah punya skill ini")
    ap.add_argument("--paket-chat", action="store_true",
                    help="buat bundle prompt .txt untuk ChatGPT/Gemini web/"
                         "Claude.ai")
    args = ap.parse_args(argv)

    if not (SUMBER_SKILL / "SKILL.md").is_file():
        sys.exit("Folder skill tidak ditemukan: %s\nJalankan installer dari "
                 "root repo skill-clone-website-universal." % SUMBER_SKILL)

    if args.daftar:
        print("website-cloner")
        print("  Clone tampilan website + semua asetnya (HTML/CSS/JS/gambar/"
              "font/video)")
        print("  jadi salinan offline, dengan laporan dan verifikasi link.")
        print("  Isi: SKILL.md, scripts/clone.py, scripts/verifikasi.py, "
              "references/ (5 panduan)")
        print("  Butuh: Python 3.9+ (stdlib saja, tanpa pip install)")
        return 0

    if args.cek:
        print("Status pemasangan website-cloner (global):")
        for nama, folder in GLOBAL.items():
            ada = (folder / NAMA_SKILL / "SKILL.md").is_file()
            print("  %-12s %s  %s" % (nama, "TERPASANG" if ada else "belum    ",
                                      folder / NAMA_SKILL))
        return 0

    if args.paket_chat:
        buat_paket_chat(ROOT / "paket-chat")
        return 0

    if args.tujuan:
        tujuan_list = [pathlib.Path(args.tujuan).expanduser()]
    elif args.proyek is not None:
        root_proyek = pathlib.Path(args.proyek).expanduser().resolve()
        agents = ([a.strip() for a in args.agent.split(",") if a.strip()]
                  or (list(PROYEK) if args.semua else ["agents", "claude"]))
        salah = [a for a in agents if a not in PROYEK]
        if salah:
            sys.exit("Agent tidak dikenal: %s. Pilihan: %s"
                     % (", ".join(salah), ", ".join(PROYEK)))
        tujuan_list = [root_proyek / PROYEK[a] for a in agents]
    else:
        agents = ([a.strip() for a in args.agent.split(",") if a.strip()]
                  or (list(GLOBAL) if args.semua else ["agents", "claude"]))
        salah = [a for a in agents if a not in GLOBAL]
        if salah:
            sys.exit("Agent tidak dikenal: %s. Pilihan: %s"
                     % (", ".join(salah), ", ".join(GLOBAL)))
        tujuan_list = [GLOBAL[a] for a in agents]

    unik = []
    for t in tujuan_list:
        if t not in unik:
            unik.append(t)
    for tujuan_root in unik:
        tujuan_root.mkdir(parents=True, exist_ok=True)
        status = pasang_ke(tujuan_root, args.timpa)
        print("%s: %s" % (tujuan_root / NAMA_SKILL, status))

    print("\nSelesai. Buka ulang agent kamu, lalu minta misalnya:")
    print('  "Clone website saya https://contoh.com jadi salinan offline '
          'lengkap dengan asetnya"')
    print("atau panggil langsung: /website-cloner (Claude Code/Cursor/"
          "Gemini), $website-cloner (Codex).")
    return 0


if __name__ == "__main__":
    sys.exit(main())
