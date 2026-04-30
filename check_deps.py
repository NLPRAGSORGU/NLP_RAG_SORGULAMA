"""
Bağımlılık kontrolü — python check_deps.py ile çalıştır
"""
import sys

packages = [
    ("langchain",              "langchain"),
    ("langchain_community",    "langchain-community"),
    ("langchain_ollama",       "langchain-ollama"),
    ("langchain_text_splitters","langchain-text-splitters"),
    ("langchain_core",         "langchain-core"),
    ("chromadb",               "chromadb"),
    ("sentence_transformers",  "sentence-transformers"),
    ("pypdf",                  "pypdf"),
    ("docx2txt",               "docx2txt"),
    ("PyQt6",                  "pyqt6"),
]

print("=" * 50)
print("Bağımlılık Kontrolü")
print("=" * 50)
missing = []
for mod, pkg in packages:
    try:
        __import__(mod)
        print(f"  ✓  {pkg}")
    except ImportError:
        print(f"  ✗  {pkg}  ← EKSİK")
        missing.append(pkg)

print()
if missing:
    print("Eksik paketleri yüklemek için:")
    print(f"  pip install {' '.join(missing)}")
else:
    print("Tüm paketler kurulu. Asıl hatayı kontrol ediyoruz...\n")
    try:
        from rag.pipeline import RAGPipeline
        print("  ✓  RAGPipeline import OK")
        p = RAGPipeline()
        print("  ✓  RAGPipeline başlatıldı")
    except Exception as e:
        import traceback
        print("  ✗  HATA:")
        traceback.print_exc()
