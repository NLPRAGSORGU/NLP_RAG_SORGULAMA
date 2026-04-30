# ============================================================
# rag/loader.py  —  Çok Formatlı Belge Yükleyici
# ============================================================
# Görev: .pdf, .docx, .md (ve .txt) dosyalarını okuyarak
# LangChain'in standart Document nesnelerine dönüştürmek.
# Her Document; sayfa/chunk içeriği + metadata (kaynak dosya
# adı, uzantı, sayfa numarası) barındırır.
# ============================================================

import os
from pathlib import Path
from typing import List

from langchain_core.documents import Document
from langchain_community.document_loaders import (
    PyPDFLoader,      # PDF: sayfa sayfa okur, sayfa no'yu metadata'ya ekler
    Docx2txtLoader,   # DOCX: tüm metni düz string olarak çıkarır
    TextLoader,       # MD / TXT: kodlamayı belirterek okur
)

# Desteklenen dosya uzantıları
SUPPORTED_EXTENSIONS: set[str] = {".pdf", ".docx", ".md", ".txt"}


def load_document(file_path: str) -> List[Document]:
    """
    Tek bir dosyayı yükler ve LangChain Document listesi döndürür.

    Args:
        file_path: Yüklenecek dosyanın tam yolu.

    Returns:
        List[Document]: Her eleman bir sayfa veya tüm dosya içeriği.

    Raises:
        ValueError: Desteklenmeyen dosya uzantısı verilirse.
        FileNotFoundError: Dosya mevcut değilse.
    """
    path = Path(file_path)

    # --- Dosya varlık kontrolü ---
    if not path.exists():
        raise FileNotFoundError(f"Dosya bulunamadı: {file_path}")

    extension = path.suffix.lower()

    # --- Uzantıya göre uygun loader seç ---
    if extension not in SUPPORTED_EXTENSIONS:
        raise ValueError(
            f"Desteklenmeyen dosya türü: '{extension}'. "
            f"Desteklenenler: {', '.join(sorted(SUPPORTED_EXTENSIONS))}"
        )

    if extension == ".pdf":
        # PyPDFLoader her sayfayı ayrı Document olarak döndürür;
        # metadata'da otomatik 'page' (0-tabanlı sayfa no) alanı gelir.
        loader = PyPDFLoader(file_path)

    elif extension == ".docx":
        # Docx2txtLoader tüm Word belgesini tek bir Document olarak döndürür.
        loader = Docx2txtLoader(file_path)

    elif extension in (".md", ".txt"):
        # TextLoader düz metin / Markdown'ı tek Document olarak okur.
        # encoding='utf-8' Türkçe karakterler için zorunlu.
        loader = TextLoader(file_path, encoding="utf-8")

    documents = loader.load()

    # --- Her Document'a kaynak meta verisi ekle ---
    # Bu meta veri sorgu sonuçlarında "hangi dosyadan geldi?" sorusunu yanıtlar.
    for doc in documents:
        doc.metadata["source_file"] = path.name          # örn. "rapor.pdf"
        doc.metadata["source_path"] = str(path.resolve()) # tam yol
        doc.metadata["file_type"]   = extension           # ".pdf", ".docx" vb.

    return documents


def load_directory(directory_path: str) -> List[Document]:
    """
    Bir dizindeki (alt dizinler dahil) tüm desteklenen dosyaları yükler.

    Args:
        directory_path: Taranacak dizin yolu.

    Returns:
        List[Document]: Tüm dosyalardan toplanan belgeler.
    """
    all_documents: List[Document] = []
    directory = Path(directory_path)

    if not directory.is_dir():
        raise NotADirectoryError(f"Geçerli bir dizin değil: {directory_path}")

    # rglob('*') ile tüm alt dizinleri özyinelemeli tara
    found_files = [
        f for f in directory.rglob("*")
        if f.is_file() and f.suffix.lower() in SUPPORTED_EXTENSIONS
    ]

    if not found_files:
        print(f"[UYARI] '{directory_path}' içinde desteklenen dosya bulunamadı.")
        return []

    for file_path in found_files:
        try:
            docs = load_document(str(file_path))
            all_documents.extend(docs)
            print(f"  ✓ Yüklendi: {file_path.name} ({len(docs)} bölüm)")
        except Exception as e:
            # Tek bir dosyadaki hata tüm yüklemeyi durdurmasın
            print(f"  ✗ Atlandı: {file_path.name} — Hata: {e}")

    return all_documents


def get_supported_extensions() -> set[str]:
    """Desteklenen dosya uzantılarının kümesini döndürür."""
    return SUPPORTED_EXTENSIONS.copy()
