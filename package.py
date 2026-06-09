#!/usr/bin/env python3
"""
package.py  -  Tasinabilir ZIP Paketi Olusturucu (GitHub Releases icin)
=======================================================================
Calistir:  python package.py

Ne yapar:
  1. dist/RAGAsistan yoksa build.py'yi calistirip .exe'yi derler.
  2. Pakete kullanicinin kendi belgelerini koymamak icin chroma_db'yi
     temizler (uygulama ilk acilista bos veritabani olusturur).
  3. Son kullaniciya yonelik "BURADAN_BASLA_OKU.txt" notunu ekler.
  4. Tum klasoru tek bir ZIP'e sikistirir.

Cikti:  RAGAsistan-Windows-portable-vX.Y.Z.zip
Bu ZIP dosyasini GitHub Releases sayfasina yukleyebilirsiniz.
"""

import shutil
import subprocess
import sys
import zipfile
from pathlib import Path

# ── Ayarlar ───────────────────────────────────────────────
ROOT     = Path(__file__).resolve().parent
APP      = "RAGAsistan"
VERSION  = "1.0.0"                       # surum numarasini buradan guncelleyin
DIST_APP = ROOT / "dist" / APP
OUT_ZIP  = ROOT / f"{APP}-Windows-portable-v{VERSION}.zip"

# Son kullaniciya gosterilecek not (ZIP'in icine konur)
OKUBENI = """\
RAG Belge Asistani — Tasinabilir Surum
======================================

ONEMLI — CALISTIRMADAN ONCE OKUYUN
----------------------------------
Bu uygulama, yapay zeka yanitlari icin bilgisayarinizda UCRETSIZ
"Ollama" programinin kurulu ve calisiyor olmasini gerektirir.

  1) Ollama'yi indirip kurun:   https://ollama.com/download
  2) Bir komut isteminde modeli indirin (tek seferlik, ~3 GB):
         ollama pull gemma3:4b
  3) Ollama'nin acik oldugundan emin olun (sistem tepsisinde calisir).

CALISTIRMA
----------
  RAGAsistan.exe dosyasina cift tiklayin.
  (Ilk acilista Turkce embedding modeli ~120 MB indirilir; internet gerekir.)

NOTLAR
------
  - "Dosya Ekle / Klasor Ekle / Semantik Arama" icin Ollama GEREKMEZ.
  - "Sorgula (LLM)" sekmesi icin Ollama acik ve gemma3:4b kurulu olmalidir.
  - Bu klasorun TAMAMINI birlikte tasiyin; RAGAsistan.exe tek basina calismaz.
"""


def run(cmd):
    print("\n>", " ".join(str(c) for c in cmd))
    if subprocess.run(cmd, cwd=ROOT).returncode != 0:
        print("HATA: komut basarisiz oldu.")
        sys.exit(1)


def main():
    print("=" * 60)
    print("  RAG Belge Asistani — Tasinabilir Paket Olusturucu")
    print("=" * 60)

    # 1) Gerekirse derle
    exe = DIST_APP / f"{APP}.exe"
    if not exe.exists():
        print("dist/ bulunamadi -> build.py calistiriliyor (10-20 dk surebilir)...")
        run([sys.executable, "build.py"])
    else:
        print("Mevcut dist/ kullaniliyor.")
        print("(Kodda degisiklik yaptiysaniz once 'python build.py' calistirin.)")

    if not exe.exists():
        print("HATA: .exe bulunamadi, paketleme durduruldu.")
        sys.exit(1)

    # 2) Kullanicinin indeksledigi verileri pakete koyma -> temiz baslat
    chroma = DIST_APP / "chroma_db"
    if chroma.exists():
        shutil.rmtree(chroma)
    chroma.mkdir(parents=True, exist_ok=True)
    print("chroma_db temizlendi (paket bos veritabaniyla baslar).")

    # 3) Son kullanici notunu ekle
    (DIST_APP / "BURADAN_BASLA_OKU.txt").write_text(OKUBENI, encoding="utf-8")
    print("BURADAN_BASLA_OKU.txt eklendi.")

    # 4) ZIP'le
    if OUT_ZIP.exists():
        OUT_ZIP.unlink()
    print("\nZIP olusturuluyor: %s" % OUT_ZIP.name)
    files = [p for p in DIST_APP.rglob("*") if p.is_file()]
    with zipfile.ZipFile(OUT_ZIP, "w", zipfile.ZIP_DEFLATED) as z:
        for i, p in enumerate(files, 1):
            # Arsiv ici yol:  RAGAsistan/...
            z.write(p, Path(APP) / p.relative_to(DIST_APP))
            if i % 200 == 0:
                print("  ... %d/%d dosya" % (i, len(files)))

    size_mb = OUT_ZIP.stat().st_size / (1024 * 1024)
    print("\n" + "=" * 60)
    print("  TAMAMLANDI!")
    print("  Dosya : %s" % OUT_ZIP)
    print("  Boyut : %.0f MB" % size_mb)
    print("  Adim  : Bu ZIP'i GitHub > Releases > 'Draft a new release'")
    print("          sayfasinda 'Attach binaries' ile yukleyin.")
    print("=" * 60)


if __name__ == "__main__":
    main()
