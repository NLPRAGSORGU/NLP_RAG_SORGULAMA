#!/usr/bin/env python3
"""
build.py  -  RAG Belge Asistani .exe Paketi Olusturucu
Calistir: python build.py
Cikti: dist\RAGAsistan\RAGAsistan.exe
"""

import subprocess
import sys
import shutil
from pathlib import Path

ROOT = Path(__file__).resolve().parent


def run(cmd: list):
    print("\n  " + " ".join(str(c) for c in cmd))
    result = subprocess.run(cmd, cwd=ROOT)
    if result.returncode != 0:
        print("HATA: Komut basarisiz oldu (exit %d)" % result.returncode)
        sys.exit(result.returncode)


def main():
    print("=" * 60)
    print("  RAG Belge Asistani -- .exe Derleme Araci")
    print("=" * 60)

    # 1. PyInstaller kurulu mu?
    try:
        import PyInstaller
        print("PyInstaller %s kurulu." % PyInstaller.__version__)
    except ImportError:
        print("PyInstaller bulunamadi, kuruluyor...")
        run([sys.executable, "-m", "pip", "install", "pyinstaller", "-q"])

    # 1b. chromadb'nin sema dogrulama zinciri icin gereken yardimci
    #     paketler kurulu mu? (rfc3987_syntax'in .lark dosyasi olmadan
    #     .exe acilisi cokuyordu.) Eksik olanlari sessizce kuruyoruz.
    helper_pkgs = {
        # rfc3987 (saf-python) kuruluysa jsonschema kirik rfc3987_syntax'e
        # hic dokunmaz -> acilis cokmesi tamamen ortadan kalkar.
        "rfc3987": "rfc3987",
        "jsonschema": "jsonschema",
        "lark": "lark",
        "rpds": "rpds-py",
        "referencing": "referencing",
    }
    missing = []
    for mod, pip_name in helper_pkgs.items():
        try:
            __import__(mod)
        except ImportError:
            missing.append(pip_name)
    if missing:
        print("Eksik yardimci paketler kuruluyor: %s" % ", ".join(missing))
        run([sys.executable, "-m", "pip", "install", "-q", *missing])

    # 2. Eski derleme ciktilarini temizle
    for folder in ["build", "dist"]:
        p = ROOT / folder
        if p.exists():
            shutil.rmtree(str(p))
            print("Eski '%s/' silindi." % folder)

    # 3. spec dosyasi var mi?
    spec = ROOT / "RAGAsistan.spec"
    if not spec.exists():
        print("HATA: '%s' bulunamadi!" % spec)
        sys.exit(1)

    # 4. Derle
    print("\nDerleniyor... (10-20 dakika surebilir)\n")
    run([
        sys.executable, "-m", "PyInstaller",
        "RAGAsistan.spec",
        "--clean",
        "--noconfirm",
    ])

    # 5. Derleme basarili mi?
    exe_path = ROOT / "dist" / "RAGAsistan" / "RAGAsistan.exe"
    if not exe_path.exists():
        print("HATA: .exe olusturulamadi.")
        sys.exit(1)

    # 5b. Kritik veri dosyasi gercekten paketlendi mi?
    #     (PyInstaller 6+ veri dosyalarini _internal/ altina koyar;
    #      eski surumler dogrudan dist/RAGAsistan/ altina koyabilir.)
    bundle = ROOT / "dist" / "RAGAsistan"
    lark_hits = list(bundle.rglob("syntax_rfc3987.lark"))
    if lark_hits:
        print("OK: rfc3987_syntax grameri paketlendi -> %s" % lark_hits[0])
    else:
        print("!" * 60)
        print("UYARI: 'syntax_rfc3987.lark' pakette bulunamadi!")
        print("Acilis hatasi tekrar edebilir. RAGAsistan.spec icindeki")
        print("collect_all('rfc3987_syntax') satirini ve paketin kurulu")
        print("oldugunu kontrol edin.")
        print("!" * 60)

    # 6. chroma_db klasorunu .exe yanina ekle
    chroma_dst = ROOT / "dist" / "RAGAsistan" / "chroma_db"
    chroma_dst.mkdir(exist_ok=True)

    # 7. Varsa mevcut veritabanini kopyala
    chroma_src = ROOT / "chroma_db"
    if chroma_src.exists():
        items = list(chroma_src.iterdir())
        if items:
            shutil.copytree(str(chroma_src), str(chroma_dst), dirs_exist_ok=True)
            print("Mevcut chroma_db .exe klasorune kopyalandi.")

    print("\n" + "=" * 60)
    print("  DERLEME TAMAMLANDI!")
    print("  Dosya: %s" % exe_path)
    print("  NOT: dist\\RAGAsistan\\ klasorunu birlikte tasiyiniz.")
    print("=" * 60)


if __name__ == "__main__":
    main()
