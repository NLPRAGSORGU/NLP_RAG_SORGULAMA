# ============================================================
# rag/_compat.py  —  Çalışma Zamanı Uyumluluk Kalkanları
# ============================================================
# Bu modül, ağır kütüphaneler (chromadb / jsonschema) import
# edilmeden ÖNCE import edilmelidir. İçindeki kalkanlar import
# anında otomatik çalışır.
#
# SORUN:
#   chromadb  ->  jsonschema  ->  (IRI format doğrulaması için)
#   önce 'rfc3987', o yoksa 'rfc3987_syntax' paketini import etmeye
#   çalışır. 'rfc3987_syntax' bir .lark gramer dosyasına ihtiyaç
#   duyar; bu dosya hem PyInstaller .exe içinde hem de bazı normal
#   kurulumlarda bulunamaz ve import sırasında ImportError DEĞİL,
#   FileNotFoundError fırlatır. jsonschema yalnızca ImportError'ı
#   yakaladığı için uygulama açılışta tamamen çöker.
#
# ÇÖZÜM:
#   'rfc3987' kuruluysa jsonschema zaten onu kullanır, sorun yok.
#   Değilse, sys.modules içine 'rfc3987_syntax' = None koyarız.
#   Python'da sys.modules[ad] = None olması, 'import ad' ifadesini
#   temiz bir ImportError'a çevirir → jsonschema bunu yakalar ve
#   (RAG için gereksiz olan) IRI format doğrulamasını sessizce atlar.
# ============================================================

import sys


def _install_rfc3987_guard() -> None:
    # rfc3987 (saf-python, veri dosyası yok) varsa hiçbir şey yapma.
    try:
        import rfc3987  # noqa: F401
        return
    except Exception:
        pass

    # rfc3987 yok → kırık 'rfc3987_syntax' paketine düşülmesini engelle.
    # Zaten yüklenmiş (ve muhtemelen kısmen kırık) bir kopyası varsa onu
    # da temizleyip None ile gölgeleyelim.
    sys.modules["rfc3987_syntax"] = None


_install_rfc3987_guard()
