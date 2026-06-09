#!/usr/bin/env python3
# ============================================================
# app.py — RAG NLP Masaüstü Uygulaması (PyQt6)
# ============================================================
# Çalıştırma : python app.py
# Gereksinim : pip install pyqt6
#
# Bölümler:
#   §1  Renk paletleri & QSS üreteci
#   §2  Arka plan iş parçacıkları (QThread)
#   §3  Sürükle-bırak dosya listesi
#   §4  Ana pencere (MainWindow)
#   §5  Giriş noktası
# ============================================================

import sys
import os
from pathlib import Path
from typing import List

# ── Çalışma dizinini uygulama klasörüne sabitle ────────────────────────────
# PyInstaller .exe olarak çalıştırıldığında __file__ exe'nin içindeki geçici
# bir yolu gösterir; doğru yol sys.executable.parent'tır.
# Python betiği olarak çalıştırıldığında __file__ kullanılır.
if getattr(sys, 'frozen', False):
    # Compiled .exe — tüm dosyalar sys.executable yanında
    APP_DIR = Path(sys.executable).resolve().parent
else:
    # Normal Python betiği
    APP_DIR = Path(__file__).resolve().parent

os.chdir(APP_DIR)
# sys.path'e de ekle → "from rag.pipeline import ..." her yerden çalışır
if str(APP_DIR) not in sys.path:
    sys.path.insert(0, str(APP_DIR))

# ── Uyumluluk kalkanı ───────────────────────────────────────────────────────
# chromadb/jsonschema -> rfc3987_syntax kaynaklı açılış çökmesini önler.
# Ağır kütüphaneler import edilmeden önce, mümkün olan en erken anda çalışır.
try:
    from rag import _compat  # noqa: F401
except Exception:
    # _compat herhangi bir sebeple yüklenemezse kalkanı satır içi uygula.
    sys.modules.setdefault("rfc3987_syntax", None)

from PyQt6.QtWidgets import (
    QApplication, QMainWindow, QWidget, QVBoxLayout, QHBoxLayout,
    QSplitter, QTabWidget, QLabel, QPushButton, QTextEdit, QLineEdit,
    QListWidget, QListWidgetItem, QTableWidget, QTableWidgetItem,
    QFileDialog, QFrame, QHeaderView, QMessageBox, QSpinBox,
    QScrollArea, QSizePolicy, QToolButton,
)
from PyQt6.QtCore import Qt, QThread, pyqtSignal, QTimer, QSize, QEvent
from PyQt6.QtGui import QColor, QDragEnterEvent, QDropEvent


# ════════════════════════════════════════════════════════════
# §1  RENK PALETLERİ VE QSS ÜRETECİ
# ════════════════════════════════════════════════════════════
# Qt Style Sheet (QSS), CSS'e benzer bir dil. Her widget türüne
# ve objectName'e göre özelleştirme yapılabilir.
# Renk değerleri sözlükten enjekte edildiği için tek bir
# make_qss() fonksiyonu hem dark hem light temayı üretir.

DARK = {
    "bg":        "#12131f", "surface":   "#1c1e2e", "surface2":  "#252840",
    "border":    "#2d3060", "primary":   "#7c6ff7", "primary_h": "#6a5ee6",
    "primary2":  "#a78bfa", "user_bub":  "#3a2f8f",
    "accent":    "#00d4aa", "text":      "#e8eaf6", "text_muted":"#7c85c2",
    "success":   "#00e676", "error":     "#ff5252", "warning":   "#ffab40",
    "input_bg":  "#0d0f1c", "scrollbar": "#2d3060", "tag_bg":    "#1e2145",
}

LIGHT = {
    "bg":        "#f0f2f8", "surface":   "#ffffff", "surface2":  "#e9ecf5",
    "border":    "#d1d6ea", "primary":   "#5c6bc0", "primary_h": "#4a57b0",
    "primary2":  "#7e57c2", "user_bub":  "#dfe3f7",
    "accent":    "#00897b", "text":      "#1a1d2e", "text_muted":"#5c6880",
    "success":   "#00897b", "error":     "#e53935", "warning":   "#f57c00",
    "input_bg":  "#f8f9fe", "scrollbar": "#c5cae9", "tag_bg":    "#e8ecf5",
}


def make_qss(t: dict) -> str:
    """
    Renk sözlüğünden (t) tüm uygulamanın Qt Style Sheet'ini üretir.
    F-string ile her renk değişkeni QSS içine yerleştirilir.
    """
    return f"""
    QMainWindow {{ background: {t['bg']}; }}

    /* Tüm widgetlar için temel font ve renk */
    QWidget {{
        background: transparent;
        color: {t['text']};
        font-family: 'Segoe UI', 'SF Pro', Arial, sans-serif;
        font-size: 13px;
    }}

    /* Kök widget arkaplan rengi */
    #root    {{ background: {t['bg']}; }}

    /* Üst başlık çubuğu (yatay gradyan) */
    #topbar  {{
        background: qlineargradient(x1:0, y1:0, x2:1, y2:0,
                    stop:0 {t['surface']}, stop:1 {t['surface2']});
        border-bottom: 1px solid {t['border']};
    }}

    /* Sol kenar çubuğu */
    #sidebar {{
        background: {t['surface']};
        border-right:  1px solid {t['border']};
    }}

    /* Özel QLabel objectName stilleri */
    QLabel#sec   {{ font-size:10px; font-weight:700; color:{t['text_muted']};
                   letter-spacing:1.5px; }}
    QLabel#title {{ font-size:15px; font-weight:700; color:{t['primary']}; }}
    QLabel#stat  {{ font-size:26px; font-weight:800; color:{t['accent']}; }}
    QLabel#hint  {{ font-size:11px; color:{t['text_muted']}; }}

    /* ── Butonlar (gradyan birincil) ── */
    QPushButton {{
        background: qlineargradient(x1:0, y1:0, x2:1, y2:1,
                    stop:0 {t['primary']}, stop:1 {t['primary2']});
        color: white; border: none;
        border-radius: 9px; padding: 9px 18px;
        font-weight: 600; min-height: 36px;
    }}
    QPushButton:hover    {{ background: {t['primary_h']}; }}
    QPushButton:pressed  {{ background: {t['primary_h']}; padding-top:10px; }}
    QPushButton:disabled {{ background: {t['surface2']}; color: {t['text_muted']}; }}

    /* İkincil / gri buton */
    QPushButton#sec {{ background:{t['surface2']}; color:{t['text']};
                      border:1px solid {t['border']}; }}
    QPushButton#sec:hover {{ background:{t['border']}; }}

    /* Tehlike / kırmızı buton */
    QPushButton#del {{ background:transparent; color:{t['error']};
                      border:1px solid {t['error']}; }}
    QPushButton#del:hover {{ background:{t['error']}; color:white; }}

    /* Tema değiştirme toggle butonu (hap şekli) */
    QPushButton#tog {{
        background:{t['surface2']}; color:{t['text']};
        border:1px solid {t['border']}; border-radius:17px;
        padding:6px 16px; min-height:32px; max-height:32px; font-size:13px;
    }}
    QPushButton#tog:hover {{ background:{t['border']}; }}

    /* ── Metin ve satır giriş alanları ── */
    QTextEdit, QLineEdit {{
        background:{t['input_bg']}; color:{t['text']};
        border:1.5px solid {t['border']}; border-radius:8px;
        padding:10px 12px; font-size:13px;
        selection-background-color:{t['primary']};
    }}
    QTextEdit:focus, QLineEdit:focus {{ border:1.5px solid {t['primary']}; }}

    /* ── Sayı giriş kutusu ── */
    QSpinBox {{
        background:{t['input_bg']}; color:{t['text']};
        border:1.5px solid {t['border']}; border-radius:6px;
        padding:6px 10px; min-width:64px;
    }}
    QSpinBox::up-button, QSpinBox::down-button
        {{ background:{t['surface2']}; border:none; width:18px; }}

    /* ── Dosya listesi ── */
    QListWidget {{
        background:{t['input_bg']}; border:1.5px solid {t['border']};
        border-radius:8px; padding:4px; outline:none;
    }}
    QListWidget::item {{ padding:9px 10px; border-radius:6px; margin:1px 2px; }}
    QListWidget::item:selected {{ background:{t['primary']}; color:white; }}
    QListWidget::item:hover:!selected {{ background:{t['surface2']}; }}

    /* ── Arama sonuçları tablosu ── */
    QTableWidget {{
        background:{t['input_bg']}; border:1.5px solid {t['border']};
        border-radius:8px; gridline-color:{t['border']}; outline:none;
    }}
    QTableWidget::item {{ padding:8px; }}
    QTableWidget::item:selected {{ background:{t['surface2']}; color:{t['text']}; }}
    QHeaderView::section {{
        background:{t['surface2']}; color:{t['text_muted']};
        border:none; border-right:1px solid {t['border']};
        padding:8px 10px; font-weight:600; font-size:11px;
    }}

    /* ── Kaydırma çubukları (ince, modern) ── */
    QScrollBar:vertical {{ background:transparent; width:7px; }}
    QScrollBar::handle:vertical {{
        background:{t['scrollbar']}; border-radius:3px; min-height:25px;
    }}
    QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical {{ height:0; }}
    QScrollBar:horizontal {{ background:transparent; height:7px; }}
    QScrollBar::handle:horizontal {{ background:{t['scrollbar']}; border-radius:3px; }}
    QScrollBar::add-line:horizontal, QScrollBar::sub-line:horizontal {{ width:0; }}

    /* ── Sekme widget'ı ── */
    QTabWidget::pane {{
        border:1.5px solid {t['border']}; border-radius:10px;
        background:{t['surface']}; top:-1px;
    }}
    QTabBar::tab {{
        background:{t['surface2']}; color:{t['text_muted']};
        border:1px solid {t['border']}; border-bottom:none;
        padding:9px 28px; border-radius:7px 7px 0 0;
        margin-right:4px; font-weight:600;
    }}
    QTabBar::tab:selected {{ background:{t['primary']}; color:white; border-color:{t['primary']}; }}
    QTabBar::tab:hover:!selected {{ background:{t['surface']}; color:{t['text']}; }}

    /* ── Durum çubuğu ── */
    QStatusBar {{
        background:{t['surface']}; border-top:1px solid {t['border']};
        color:{t['text_muted']}; font-size:12px; padding:3px 10px;
    }}

    /* ── Yatay/dikey çizgi ayraçlar ── */
    QFrame[frameShape="4"], QFrame[frameShape="5"]
        {{ color:{t['border']}; max-height:1px; }}

    /* ════ DOSYA SATIRI (tek tek silme) ════ */
    QLabel#fileName  {{ font-size:12.5px; color:{t['text']}; }}
    QLabel#chunkBadge {{
        background:{t['surface2']}; color:{t['text_muted']};
        border-radius:9px; padding:1px 7px; font-size:10px; font-weight:700;
        min-width:16px;
    }}
    QToolButton#rowDel {{
        background:transparent; color:{t['text_muted']};
        border:none; border-radius:11px; font-size:13px;
        min-width:22px; max-width:22px; min-height:22px; max-height:22px;
    }}
    QToolButton#rowDel:hover {{ background:{t['error']}; color:white; }}

    /* ════ SOHBET ALANI ════ */
    QScrollArea#chatArea {{ background:{t['bg']}; border:1.5px solid {t['border']};
                            border-radius:12px; }}
    QScrollArea#chatArea > QWidget > QWidget {{ background:transparent; }}

    /* Kullanıcı baloncuğu (sağ) */
    QFrame#userBubble {{
        background:{t['user_bub']};
        border:1px solid {t['primary']}; border-radius:14px;
    }}
    /* Asistan baloncuğu (sol) */
    QFrame#botBubble {{
        background:{t['surface']};
        border:1px solid {t['border']}; border-radius:14px;
    }}
    QLabel#bubbleHead {{ font-size:10px; font-weight:700; color:{t['text_muted']};
                         letter-spacing:0.5px; }}
    QLabel#bubbleBody {{ font-size:13.5px; color:{t['text']}; line-height:150%; }}

    /* Baloncuk içi mini butonlar (Kopyala/Kaydet) */
    QToolButton#miniBtn {{
        background:{t['surface2']}; color:{t['text_muted']};
        border:1px solid {t['border']}; border-radius:7px;
        padding:3px 10px; font-size:11px;
    }}
    QToolButton#miniBtn:hover {{ background:{t['primary']}; color:white;
                                 border-color:{t['primary']}; }}

    /* ════ SOHBET GİRİŞ ÇUBUĞU ════ */
    QFrame#inputBar {{
        background:{t['surface']}; border:1.5px solid {t['border']};
        border-radius:12px;
    }}
    QFrame#inputBar QTextEdit {{ border:none; background:transparent; padding:4px; }}

    /* Gönder butonu (vurgulu gradyan) */
    QPushButton#send {{
        background: qlineargradient(x1:0, y1:0, x2:1, y2:1,
                    stop:0 {t['primary']}, stop:1 {t['accent']});
        border-radius:10px; font-size:13px; font-weight:700;
    }}
    QPushButton#send:hover {{ background:{t['primary_h']}; }}
    """


# ════════════════════════════════════════════════════════════
# §2  ARKA PLAN İŞ PARÇACIKLARI (QThread)
# ════════════════════════════════════════════════════════════
# PyQt6'da UI daima ana (main) thread'de çalışır. LLM çağrısı,
# model yükleme veya indexleme gibi ağır işlemler ana thread'i
# bloklar ve pencere donar. Çözüm: her işlem için QThread
# alt sınıfı oluşturulur, iş run() içinde çalışır, sonuç
# pyqtSignal ile ana thread'e iletilir → UI güncellenir.

class InitWorker(QThread):
    """RAGPipeline nesnesini arka planda oluşturur.
    Embedding modeli ilk yüklemede ~3-8 saniye sürebilir."""
    done  = pyqtSignal(object)  # başarı: pipeline nesnesi
    error = pyqtSignal(str)     # hata: mesaj string'i

    def run(self):
        try:
            from rag.pipeline import RAGPipeline
            self.done.emit(RAGPipeline())
        except Exception as e:
            import traceback
            self.error.emit(traceback.format_exc())


class IndexWorker(QThread):
    """Tek bir dosyayı ChromaDB'ye indexler."""
    done  = pyqtSignal(int, str)  # (chunk sayısı, dosya adı)
    error = pyqtSignal(str)

    def __init__(self, pipeline, path: str):
        super().__init__()
        self._pipeline = pipeline
        self._path     = path

    def run(self):
        try:
            n = self._pipeline.index_file(self._path)
            self.done.emit(n, Path(self._path).name)
        except Exception as e:
            self.error.emit(str(e))


class DirIndexWorker(QThread):
    """Bir dizindeki tüm desteklenen dosyaları indexler."""
    done  = pyqtSignal(dict)  # {"total_docs": int, "total_chunks": int}
    error = pyqtSignal(str)

    def __init__(self, pipeline, directory: str):
        super().__init__()
        self._pipeline  = pipeline
        self._directory = directory

    def run(self):
        try:
            self.done.emit(self._pipeline.index_directory(self._directory))
        except Exception as e:
            self.error.emit(str(e))


class QueryWorker(QThread):
    """RAG zincirini çalıştırır: retrieval + LLM yanıt üretimi."""
    done  = pyqtSignal(dict)  # {"answer": str, "sources": list, ...}
    error = pyqtSignal(str)

    def __init__(self, pipeline, question: str, k: int):
        super().__init__()
        self._pipeline = pipeline
        self._question = question
        self._k        = k

    def run(self):
        try:
            self.done.emit(self._pipeline.query(self._question, k=self._k))
        except Exception as e:
            self.error.emit(str(e))


class SearchWorker(QThread):
    """LLM kullanmadan semantik benzerlik araması yapar."""
    done  = pyqtSignal(list)  # [(Document, score), ...]
    error = pyqtSignal(str)

    def __init__(self, pipeline, query: str, k: int):
        super().__init__()
        self._pipeline = pipeline
        self._query    = query
        self._k        = k

    def run(self):
        try:
            self.done.emit(self._pipeline.search(self._query, k=self._k))
        except Exception as e:
            self.error.emit(str(e))


class StreamWorker(QThread):
    """RAG yanıtını TOKEN TOKEN akıtır (streaming).
    Önce kaynak bilgisini (meta) yayar, sonra her token'ı tek tek
    'token' sinyaliyle gönderir, en sonunda 'finished_ok' ile biter."""
    meta        = pyqtSignal(dict)  # {"sources","source_scores","chunks_used",...}
    token       = pyqtSignal(str)   # yanıtın bir parçası
    finished_ok = pyqtSignal()      # akış tamamlandı
    error       = pyqtSignal(str)

    def __init__(self, pipeline, question: str, k: int):
        super().__init__()
        self._pipeline = pipeline
        self._question = question
        self._k        = k

    def run(self):
        try:
            ctx = self._pipeline.retrieve(self._question, k=self._k)
            # Kaynakları hemen bildir (yanıt akarken rozet gösterilebilir)
            self.meta.emit({
                "sources"         : ctx["sources"],
                "source_scores"   : ctx["source_scores"],
                "chunks_used"     : ctx["chunks_used"],
                "chunks_requested": ctx["chunks_requested"],
            })
            for tok in self._pipeline.stream_answer(self._question, ctx["context"]):
                self.token.emit(tok)
            self.finished_ok.emit()
        except Exception as e:
            self.error.emit(str(e))


class DeleteWorker(QThread):
    """Tek bir dosyaya ait tüm chunk'ları arka planda siler."""
    done  = pyqtSignal(str, int)  # (dosya adı, silinen chunk sayısı)
    error = pyqtSignal(str)

    def __init__(self, pipeline, source_file: str):
        super().__init__()
        self._pipeline    = pipeline
        self._source_file = source_file

    def run(self):
        try:
            n = self._pipeline.delete_file(self._source_file)
            self.done.emit(self._source_file, n)
        except Exception as e:
            self.error.emit(str(e))


# ════════════════════════════════════════════════════════════
# §3  SÜRÜKLE-BIRAK DOSYA LİSTESİ
# ════════════════════════════════════════════════════════════

class DropList(QListWidget):
    """
    QListWidget alt sınıfı: Dosya Gezgini'nden sürüklenen
    dosyaları kabul eder ve files_dropped sinyali yayar.
    setAcceptDrops(True) ile drop olayları etkinleştirilir;
    dragEnterEvent sadece dosya URL'lerini geçer.
    """
    files_dropped = pyqtSignal(list)  # yerel dosya yolları listesi

    def __init__(self):
        super().__init__()
        self.setAcceptDrops(True)
        self.setDragDropMode(QListWidget.DragDropMode.DropOnly)

    def dragEnterEvent(self, e: QDragEnterEvent):
        # Yalnızca dosya URL'si içeren sürüklemeleri kabul et
        e.acceptProposedAction() if e.mimeData().hasUrls() else e.ignore()

    def dragMoveEvent(self, e):
        e.acceptProposedAction() if e.mimeData().hasUrls() else e.ignore()

    def dropEvent(self, e: QDropEvent):
        # Sürüklenen URL'leri yerel dosya yoluna dönüştür
        paths = [u.toLocalFile() for u in e.mimeData().urls() if u.isLocalFile()]
        if paths:
            self.files_dropped.emit(paths)


# ════════════════════════════════════════════════════════════
# §3b  DOSYA SATIRI (tek tek silme butonlu)
# ════════════════════════════════════════════════════════════

_FILE_ICONS = {".pdf": "📕", ".docx": "📘", ".md": "📗", ".txt": "📄"}


class FileRow(QWidget):
    """Sidebar dosya listesindeki bir satır: ikon + ad + chunk sayısı + ✕.
    ✕ butonuna basılınca on_delete(dosya_adı) çağrılır."""

    def __init__(self, source_file: str, chunk_count: int, on_delete):
        super().__init__()
        icon = _FILE_ICONS.get(Path(source_file).suffix.lower(), "📄")

        h = QHBoxLayout(self)
        h.setContentsMargins(8, 5, 6, 5)
        h.setSpacing(8)

        name = QLabel(f"{icon}  {source_file}")
        name.setObjectName("fileName")
        name.setToolTip(source_file)
        # Uzun adlar satırı taşırmasın
        name.setSizePolicy(QSizePolicy.Policy.Ignored, QSizePolicy.Policy.Preferred)
        h.addWidget(name, stretch=1)

        badge = QLabel(str(chunk_count))
        badge.setObjectName("chunkBadge")
        badge.setToolTip(f"{chunk_count} chunk")
        badge.setAlignment(Qt.AlignmentFlag.AlignCenter)
        h.addWidget(badge)

        btn = QToolButton()
        btn.setText("✕")
        btn.setObjectName("rowDel")
        btn.setCursor(Qt.CursorShape.PointingHandCursor)
        btn.setToolTip(f"'{source_file}' dosyasını sil")
        btn.clicked.connect(lambda: on_delete(source_file))
        h.addWidget(btn)


# ════════════════════════════════════════════════════════════
# §3c  SOHBET BALONCUĞU
# ════════════════════════════════════════════════════════════

class ChatBubble(QWidget):
    """Sohbet görünümünde tek bir mesaj baloncuğu.
    role='user'  → sağa yaslı, vurgu renkli.
    role='bot'   → sola yaslı; gövde + (sonradan) kaynak rozetleri ve
                   Kopyala / Kaydet butonları eklenebilir."""

    def __init__(self, role: str, theme: dict, text: str = ""):
        super().__init__()
        self._role  = role
        self._theme = theme
        self._text  = text

        outer = QHBoxLayout(self)
        outer.setContentsMargins(2, 2, 2, 2)

        self.bubble = QFrame()
        self.bubble.setObjectName("userBubble" if role == "user" else "botBubble")
        self.bubble.setMaximumWidth(700)
        bv = QVBoxLayout(self.bubble)
        bv.setContentsMargins(14, 10, 14, 10)
        bv.setSpacing(6)

        head = QLabel("🧑  Sen" if role == "user" else "🤖  Asistan")
        head.setObjectName("bubbleHead")
        bv.addWidget(head)

        self.body = QLabel(text)
        self.body.setObjectName("bubbleBody")
        self.body.setTextFormat(Qt.TextFormat.PlainText)
        self.body.setWordWrap(True)
        self.body.setTextInteractionFlags(Qt.TextInteractionFlag.TextSelectableByMouse)
        bv.addWidget(self.body)

        self._extra = bv  # footer eklemek için referans

        if role == "user":
            outer.addStretch()
            outer.addWidget(self.bubble)
        else:
            outer.addWidget(self.bubble)
            outer.addStretch()

    # ── Akış sırasında metni büyüt ──
    def append(self, chunk: str):
        self._text += chunk
        self.body.setText(self._text)

    def set_text(self, text: str):
        self._text = text
        self.body.setText(text)

    def text(self) -> str:
        return self._text

    # ── Yanıt bittiğinde: kaynak rozetleri + aksiyon butonları ──
    def add_footer(self, sources, source_scores, on_copy, on_save):
        if sources:
            tagwrap = QWidget()
            fl = QHBoxLayout(tagwrap)
            fl.setContentsMargins(0, 4, 0, 0)
            fl.setSpacing(6)
            lab = QLabel("📄")
            lab.setObjectName("hint")
            fl.addWidget(lab)
            for s in sources:
                score = source_scores.get(s)
                score_txt = f"  {score:.0%}" if score is not None else ""
                if score is not None and score >= 0.65:
                    bc = self._theme["success"]
                elif score is not None and score >= 0.35:
                    bc = self._theme["warning"]
                else:
                    bc = self._theme["border"]
                tag = QLabel(f"  {s}{score_txt}  ")
                tag.setStyleSheet(
                    f"background:{self._theme['tag_bg']};"
                    f"color:{self._theme['primary']};"
                    f"border:1.5px solid {bc};"
                    "border-radius:10px; padding:2px 8px; font-size:11px;"
                )
                fl.addWidget(tag)
            fl.addStretch()
            self._extra.addWidget(tagwrap)

        # Aksiyon butonları
        actwrap = QWidget()
        al = QHBoxLayout(actwrap)
        al.setContentsMargins(0, 2, 0, 0)
        al.setSpacing(6)
        b_copy = QToolButton(); b_copy.setText("⧉  Kopyala")
        b_copy.setObjectName("miniBtn")
        b_copy.setCursor(Qt.CursorShape.PointingHandCursor)
        # clicked sinyali gizli bir 'checked' bool gönderir; lambda'daki
        # yakalanan argümanları ezmesin diye *_ ile yutuyoruz.
        b_copy.clicked.connect(lambda *_: on_copy())
        b_save = QToolButton(); b_save.setText("⭳  Kaydet")
        b_save.setObjectName("miniBtn")
        b_save.setCursor(Qt.CursorShape.PointingHandCursor)
        b_save.clicked.connect(lambda *_: on_save())
        al.addWidget(b_copy)
        al.addWidget(b_save)
        al.addStretch()
        self._extra.addWidget(actwrap)


# ════════════════════════════════════════════════════════════
# §4  ANA PENCERE
# ════════════════════════════════════════════════════════════

class MainWindow(QMainWindow):
    """
    Uygulamanın ana penceresi. Üç bölümden oluşur:
      • _mk_topbar()  → başlık + tema toggle
      • _mk_sidebar() → dosya yönetimi + istatistik
      • _mk_main()    → sekme paneli (Sorgula / Ara)
    """

    def __init__(self):
        super().__init__()
        self.pipeline: object       = None   # RAGPipeline (InitWorker'dan gelir)
        self._dark:    bool         = True   # Başlangıç: koyu tema
        self._theme:   dict         = DARK
        self._workers: List[QThread] = []    # Aktif worker'lar (GC koruması)

        self.setWindowTitle("RAG Belge Asistanı")
        self.setMinimumSize(1060, 680)
        self.resize(1280, 800)

        self._build_ui()
        self._apply_theme()

        # UI göründükten 300ms sonra arka planda pipeline başlat.
        # Doğrudan __init__'te başlatmak pencere gösterilmeden önce
        # modelin yüklenmesini engeller.
        QTimer.singleShot(300, self._start_init)

    # ── Ana UI iskelet ────────────────────────────────────────

    def _build_ui(self):
        root = QWidget()
        root.setObjectName("root")
        self.setCentralWidget(root)

        vbox = QVBoxLayout(root)
        vbox.setContentsMargins(0, 0, 0, 0)
        vbox.setSpacing(0)

        # 1) Üst çubuk
        vbox.addWidget(self._mk_topbar())

        # 2) İçerik: sidebar (sabit genişlik) | ana panel (esnek)
        sp = QSplitter(Qt.Orientation.Horizontal)
        sp.setHandleWidth(0)                    # bölücü çizgi görünmesin
        sp.addWidget(self._mk_sidebar())
        sp.addWidget(self._mk_main())
        sp.setStretchFactor(1, 1)               # ana panel genişlesin
        vbox.addWidget(sp, stretch=1)

        self.statusBar().showMessage("⚙️  Başlatılıyor, lütfen bekleyin...")

    # ── Üst çubuk ─────────────────────────────────────────────

    def _mk_topbar(self) -> QWidget:
        w = QWidget()
        w.setObjectName("topbar")
        w.setFixedHeight(52)

        h = QHBoxLayout(w)
        h.setContentsMargins(20, 0, 20, 0)

        # Uygulama başlığı
        title = QLabel("🔍  RAG Belge Asistanı")
        title.setObjectName("title")
        h.addWidget(title)
        h.addStretch()

        # Dark / Light tema geçiş butonu
        self.btn_theme = QPushButton("☀️  Açık Tema")
        self.btn_theme.setObjectName("tog")
        self.btn_theme.clicked.connect(self._toggle_theme)
        h.addWidget(self.btn_theme)
        return w

    # ── Sol kenar çubuğu ──────────────────────────────────────

    def _mk_sidebar(self) -> QWidget:
        w = QWidget()
        w.setObjectName("sidebar")
        w.setFixedWidth(265)

        v = QVBoxLayout(w)
        v.setContentsMargins(14, 16, 14, 16)
        v.setSpacing(10)

        # Başlık
        sec1 = QLabel("BELGELER")
        sec1.setObjectName("sec")
        v.addWidget(sec1)

        # Sürükle-bırak dosya listesi
        # Kullanıcı buraya dosya sürüklediğinde _on_dropped tetiklenir
        self.file_list = DropList()
        self.file_list.setMinimumHeight(180)
        self.file_list.files_dropped.connect(self._on_dropped)
        v.addWidget(self.file_list)

        # Yükleme butonları
        b_file = QPushButton("📄  Dosya Ekle")
        b_file.clicked.connect(self._pick_files)
        v.addWidget(b_file)

        b_folder = QPushButton("📁  Klasör Ekle")
        b_folder.setObjectName("sec")
        b_folder.clicked.connect(self._pick_folder)
        v.addWidget(b_folder)

        b_clear = QPushButton("🗑  Veritabanını Temizle")
        b_clear.setObjectName("del")
        b_clear.clicked.connect(self._clear_db)
        v.addWidget(b_clear)

        # Yatay ayırıcı çizgi
        sep = QFrame()
        sep.setFrameShape(QFrame.Shape.HLine)
        v.addWidget(sep)

        # İstatistik: toplam chunk sayısı
        sec2 = QLabel("İSTATİSTİK")
        sec2.setObjectName("sec")
        v.addWidget(sec2)

        self.lbl_count = QLabel("0")
        self.lbl_count.setObjectName("stat")
        self.lbl_count.setAlignment(Qt.AlignmentFlag.AlignCenter)
        v.addWidget(self.lbl_count)

        lbl_desc = QLabel("chunk indexlendi")
        lbl_desc.setObjectName("hint")
        lbl_desc.setAlignment(Qt.AlignmentFlag.AlignCenter)
        v.addWidget(lbl_desc)

        v.addStretch()

        # Alt ipucu
        hint = QLabel("💡 Dosyaları sürükleyip bırakabilirsiniz")
        hint.setObjectName("hint")
        hint.setWordWrap(True)
        hint.setAlignment(Qt.AlignmentFlag.AlignCenter)
        v.addWidget(hint)
        return w

    # ── Ana panel (sekmeler) ──────────────────────────────────

    def _mk_main(self) -> QWidget:
        w = QWidget()
        v = QVBoxLayout(w)
        v.setContentsMargins(16, 16, 16, 16)

        tabs = QTabWidget()
        tabs.addTab(self._mk_query_tab(),  "🤖  Sorgula (LLM)")
        tabs.addTab(self._mk_search_tab(), "🔎  Semantik Ara")
        v.addWidget(tabs)
        return w

    # ── Sekme 1: LLM Sorgulama ────────────────────────────────

    def _mk_query_tab(self) -> QWidget:
        w = QWidget()
        v = QVBoxLayout(w)
        v.setContentsMargins(18, 16, 18, 16)
        v.setSpacing(10)

        # ── Üst satır: başlık + "Sohbeti Temizle" ──
        top = QHBoxLayout()
        lbl_q = QLabel("SOHBET")
        lbl_q.setObjectName("sec")
        top.addWidget(lbl_q)
        top.addStretch()
        self.btn_clear_chat = QPushButton("🧹  Sohbeti Temizle")
        self.btn_clear_chat.setObjectName("sec")
        self.btn_clear_chat.clicked.connect(self._clear_chat)
        top.addWidget(self.btn_clear_chat)
        v.addLayout(top)

        # ── Sohbet akışı (kaydırılabilir baloncuk listesi) ──
        self.chat_area = QScrollArea()
        self.chat_area.setObjectName("chatArea")
        self.chat_area.setWidgetResizable(True)
        chat_host = QWidget()
        self.chat_layout = QVBoxLayout(chat_host)
        self.chat_layout.setContentsMargins(6, 6, 6, 6)
        self.chat_layout.setSpacing(10)
        self.chat_layout.addStretch()           # baloncuklar üstte toplanır
        self.chat_area.setWidget(chat_host)
        v.addWidget(self.chat_area, stretch=1)

        # Başlangıç karşılama mesajı
        self._chat_placeholder = QLabel(
            "🤖  Belgeleriniz hakkında soru sorun.\n"
            "Yanıt, kaynaklarıyla birlikte burada akacak."
        )
        self._chat_placeholder.setObjectName("hint")
        self._chat_placeholder.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.chat_layout.insertWidget(0, self._chat_placeholder)

        # ── Alt giriş çubuğu (sohbet tarzı) ──
        bar = QFrame()
        bar.setObjectName("inputBar")
        hb = QHBoxLayout(bar)
        hb.setContentsMargins(10, 8, 10, 8)
        hb.setSpacing(8)

        self.q_input = QTextEdit()
        self.q_input.setPlaceholderText(
            "Sorunuzu yazın…  (Enter = gönder, Shift+Enter = yeni satır)"
        )
        self.q_input.setMaximumHeight(64)
        self.q_input.installEventFilter(self)   # Enter ile gönderme
        hb.addWidget(self.q_input, stretch=1)

        kbox = QVBoxLayout()
        kbox.setSpacing(2)
        klbl = QLabel("k")
        klbl.setObjectName("hint")
        klbl.setAlignment(Qt.AlignmentFlag.AlignCenter)
        kbox.addWidget(klbl)
        self.q_k = QSpinBox()
        self.q_k.setRange(1, 20)
        self.q_k.setValue(5)
        self.q_k.setToolTip("Bağlam olarak kullanılacak chunk sayısı")
        kbox.addWidget(self.q_k)
        hb.addLayout(kbox)

        self.btn_query = QPushButton("➤  Gönder")
        self.btn_query.setObjectName("send")
        self.btn_query.setMinimumWidth(120)
        self.btn_query.clicked.connect(self._run_query)
        hb.addWidget(self.btn_query)

        v.addWidget(bar)

        # Sohbet durumu
        self._chat_history = []     # [{"q":..., "a":..., "sources":[...]}]
        self._cur_bubble   = None   # akış sırasındaki aktif asistan baloncuğu
        self._cur_meta     = {}
        return w

    # ── Sekme 2: Semantik Arama ───────────────────────────────

    def _mk_search_tab(self) -> QWidget:
        w = QWidget()
        v = QVBoxLayout(w)
        v.setContentsMargins(18, 18, 18, 18)
        v.setSpacing(12)

        # Arama satırı
        lbl_s = QLabel("ARANACAK METİN")
        lbl_s.setObjectName("sec")
        v.addWidget(lbl_s)

        row = QHBoxLayout()
        self.s_input = QLineEdit()
        self.s_input.setPlaceholderText(
            "Anahtar kelime veya cümle... (Enter ile ara)"
        )
        # Enter tuşuna basılınca da arama başlatılır
        self.s_input.returnPressed.connect(self._run_search)
        row.addWidget(self.s_input)

        row.addWidget(QLabel("k:"))
        self.s_k = QSpinBox()
        self.s_k.setRange(1, 20)
        self.s_k.setValue(5)
        row.addWidget(self.s_k)

        self.btn_search = QPushButton("🔎  Ara")
        self.btn_search.setMinimumWidth(110)
        self.btn_search.clicked.connect(self._run_search)
        row.addWidget(self.btn_search)
        v.addLayout(row)

        # Sonuç başlığı + dışa aktarma butonları
        rhead = QHBoxLayout()
        lbl_r = QLabel("SONUÇLAR")
        lbl_r.setObjectName("sec")
        rhead.addWidget(lbl_r)
        rhead.addStretch()
        self.btn_res_copy = QPushButton("⧉  Kopyala")
        self.btn_res_copy.setObjectName("sec")
        self.btn_res_copy.clicked.connect(self._copy_results)
        self.btn_res_save = QPushButton("⭳  Kaydet")
        self.btn_res_save.setObjectName("sec")
        self.btn_res_save.clicked.connect(self._save_results)
        rhead.addWidget(self.btn_res_copy)
        rhead.addWidget(self.btn_res_save)
        v.addLayout(rhead)

        self._last_results = []   # dışa aktarma için son arama sonuçları

        self.tbl = QTableWidget(0, 4)
        self.tbl.setHorizontalHeaderLabels(
            ["#", "Kaynak Dosya", "Benzerlik", "İçerik Önizlemesi"]
        )
        hdr = self.tbl.horizontalHeader()
        hdr.setSectionResizeMode(0, QHeaderView.ResizeMode.Fixed)
        hdr.setSectionResizeMode(1, QHeaderView.ResizeMode.ResizeToContents)
        hdr.setSectionResizeMode(2, QHeaderView.ResizeMode.Fixed)
        hdr.setSectionResizeMode(3, QHeaderView.ResizeMode.Stretch)
        self.tbl.setColumnWidth(0, 38)
        self.tbl.setColumnWidth(2, 100)
        # Tablo hücrelerine doğrudan yazma engellendi
        self.tbl.setEditTriggers(QTableWidget.EditTrigger.NoEditTriggers)
        # Satır bazında seçim
        self.tbl.setSelectionBehavior(QTableWidget.SelectionBehavior.SelectRows)
        self.tbl.verticalHeader().setVisible(False)
        v.addWidget(self.tbl, stretch=1)
        return w

    # ── Pipeline Başlatma ──────────────────────────────────────

    def _start_init(self):
        """RAGPipeline'ı arka planda başlatır."""
        self.statusBar().showMessage(
            "⏳  Embedding modeli yükleniyor (ilk çalıştırmada ~3-8 saniye)..."
        )
        self._busy(True)
        w = InitWorker()
        w.done.connect(self._on_ready)
        w.error.connect(self._on_init_error)   # lambda yerine güvenli metod
        self._keep(w)
        w.start()

    def _on_ready(self, pipeline):
        """Pipeline hazır olduğunda: istatistikleri ve dosya listesini yükle."""
        self.pipeline = pipeline
        self._busy(False)
        self.statusBar().showMessage("✅  Model hazır. Dosya yükleyebilirsiniz.")
        self._refresh()

    def _on_init_error(self, traceback_text: str):
        """
        Pipeline başlatma hatası. Butonları her durumda geri aç,
        tam hata mesajını kaydırılabilir pencerede göster ve diske yaz.
        """
        # Hata log'unu .exe yanına yaz — kullanıcı inceleyebilsin
        try:
            log_path = APP_DIR / "startup_error.log"
            log_path.write_text(traceback_text, encoding="utf-8")
        except Exception:
            pass

        self._busy(False)          # butonları mutlaka aç
        self.statusBar().showMessage("❌  Başlatma başarısız — startup_error.log incelenebilir.")
        self._err("Başlatma Hatası", traceback_text)

    # ── Dosya İşlemleri ───────────────────────────────────────

    def _pick_files(self):
        """Standart dosya seçici iletişim kutusu."""
        if not self._ready():
            return
        paths, _ = QFileDialog.getOpenFileNames(
            self, "Dosya Seç", "",
            "Desteklenen Dosyalar (*.pdf *.docx *.md *.txt)"
        )
        for p in paths:
            self._do_index(p)

    def _pick_folder(self):
        """Klasör seçici iletişim kutusu."""
        if not self._ready():
            return
        folder = QFileDialog.getExistingDirectory(self, "Klasör Seç")
        if folder:
            self._do_index_dir(folder)

    def _on_dropped(self, paths: list):
        """Sürükle-bırak ile gelen dosyaları işler."""
        if not self._ready():
            return
        for p in paths:
            self._do_index(p)

    def _do_index(self, path: str):
        """Tek dosyayı arka planda indexler."""
        name = Path(path).name
        self.statusBar().showMessage(f"⏳  '{name}' indexleniyor...")
        self._busy(True)
        w = IndexWorker(self.pipeline, path)
        w.done.connect(lambda n, nm: (
            self.statusBar().showMessage(f"✅  '{nm}' → {n} parça oluşturuldu."),
            self._refresh(),
            self._busy(False)
        ))
        w.error.connect(lambda e: (
            self._err("İndexleme Hatası", e),
            self._busy(False)
        ))
        self._keep(w)
        w.start()

    def _do_index_dir(self, folder: str):
        """Tüm dizini arka planda indexler."""
        self.statusBar().showMessage("⏳  Dizin indexleniyor...")
        self._busy(True)
        w = DirIndexWorker(self.pipeline, folder)
        w.done.connect(lambda r: (
            self.statusBar().showMessage(
                f"✅  {r['total_docs']} belge, {r['total_chunks']} parça indexlendi."
            ),
            self._refresh(),
            self._busy(False)
        ))
        w.error.connect(lambda e: (
            self._err("İndexleme Hatası", e),
            self._busy(False)
        ))
        self._keep(w)
        w.start()

    def _clear_db(self):
        """Veritabanını temizlemeden önce onay iletişim kutusu gösterir."""
        if not self._ready():
            return
        reply = QMessageBox.question(
            self, "Emin misiniz?",
            "Tüm indexlenmiş belgeler kalıcı olarak silinecek!",
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.Cancel
        )
        if reply == QMessageBox.StandardButton.Yes:
            self.pipeline.clear_all()
            self.file_list.clear()
            self._refresh()
            self.statusBar().showMessage("🗑  Veritabanı temizlendi.")

    # ── Sorgulama (LLM) ───────────────────────────────────────

    # ── Sohbet yardımcıları ──

    def eventFilter(self, obj, event):
        """q_input içinde Enter = gönder, Shift+Enter = yeni satır."""
        if obj is self.q_input and event.type() == QEvent.Type.KeyPress:
            if event.key() in (Qt.Key.Key_Return, Qt.Key.Key_Enter):
                if event.modifiers() & Qt.KeyboardModifier.ShiftModifier:
                    return False                      # yeni satır ekle
                self._run_query()
                return True                           # gönderildi
        return super().eventFilter(obj, event)

    def _add_bubble(self, role: str, text: str = "") -> ChatBubble:
        """Sohbet akışına yeni bir baloncuk ekler ve döndürür."""
        if getattr(self, "_chat_placeholder", None) is not None:
            self._chat_placeholder.setParent(None)
            self._chat_placeholder = None
        bubble = ChatBubble(role, self._theme, text)
        # En sondaki stretch'ten hemen önce ekle
        self.chat_layout.insertWidget(self.chat_layout.count() - 1, bubble)
        self._scroll_chat_bottom()
        return bubble

    def _scroll_chat_bottom(self):
        """Sohbeti en alta kaydırır (yeni mesaj görünür kalsın)."""
        QTimer.singleShot(0, lambda: self.chat_area.verticalScrollBar().setValue(
            self.chat_area.verticalScrollBar().maximum()
        ))

    def _clear_chat(self):
        """Tüm sohbet geçmişini ekrandan temizler (veritabanına dokunmaz)."""
        while self.chat_layout.count() > 1:          # son eleman stretch
            item = self.chat_layout.takeAt(0)
            wdg  = item.widget()
            if wdg is not None:
                wdg.setParent(None)
        self._chat_history = []
        self._cur_bubble   = None
        self._chat_placeholder = QLabel(
            "🤖  Belgeleriniz hakkında soru sorun.\n"
            "Yanıt, kaynaklarıyla birlikte burada akacak."
        )
        self._chat_placeholder.setObjectName("hint")
        self._chat_placeholder.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.chat_layout.insertWidget(0, self._chat_placeholder)
        self.statusBar().showMessage("🧹  Sohbet temizlendi.")

    # ── Sorgulama (akışlı / streaming) ─────────────────────────

    def _run_query(self):
        """RAG zincirini başlatır; yanıt token token akar."""
        if not self._ready():
            return
        if self._cur_bubble is not None:
            return                                    # akış sürüyorsa yeni sorgu alma
        q = self.q_input.toPlainText().strip()
        if not q:
            self.statusBar().showMessage("⚠️  Soru boş olamaz.")
            return
        if self.pipeline.get_stats()["total_chunks"] == 0:
            self._err("Boş Veritabanı", "Önce en az bir belge indexleyin.")
            return

        self._add_bubble("user", q)                   # kullanıcı baloncuğu
        self.q_input.clear()
        self._cur_bubble = self._add_bubble("bot", "▍")  # boş asistan baloncuğu
        self._cur_question = q
        self._cur_meta = {}

        self.btn_query.setEnabled(False)
        self.statusBar().showMessage("🤖  Ollama / gemma3:4b yanıtlıyor...")

        w = StreamWorker(self.pipeline, q, self.q_k.value())
        w.meta.connect(self._on_stream_meta)
        w.token.connect(self._on_stream_token)
        w.finished_ok.connect(self._on_stream_done)
        w.error.connect(self._on_stream_error)
        self._keep(w)
        w.start()

    def _on_stream_meta(self, meta: dict):
        """Kaynak bilgisi (yanıt akmaya başlamadan önce gelir)."""
        self._cur_meta = meta

    def _on_stream_token(self, tok: str):
        """Gelen her token'ı aktif baloncuğa ekler."""
        if self._cur_bubble is None:
            return
        if self._cur_bubble.text() in ("", "▍"):      # imleç placeholder'ı temizle
            self._cur_bubble.set_text("")
        self._cur_bubble.append(tok)
        self._scroll_chat_bottom()

    def _on_stream_done(self):
        """Akış bitince: kaynak rozetleri + Kopyala/Kaydet butonları."""
        bubble = self._cur_bubble
        if bubble is None:
            return
        answer = bubble.text().strip() or "Bu bilgi mevcut belgelerde bulunamadı."
        bubble.set_text(answer)

        sources  = self._cur_meta.get("sources", [])
        scores   = self._cur_meta.get("source_scores", {})
        question = getattr(self, "_cur_question", "")

        self._chat_history.append(
            {"q": question, "a": answer, "sources": sources}
        )
        bubble.add_footer(
            sources, scores,
            on_copy=lambda a=answer: self._copy_text(a),
            on_save=lambda q=question, a=answer, s=sources: self._save_answer(q, a, s),
        )

        cu = self._cur_meta.get("chunks_used", "?")
        cr = self._cur_meta.get("chunks_requested", "?")
        self.statusBar().showMessage(
            f"✅  Yanıt hazır  •  {cu}/{cr} chunk  •  "
            f"Kaynak: {', '.join(sources) if sources else '—'}"
        )
        self.btn_query.setEnabled(True)
        self._cur_bubble = None
        self._scroll_chat_bottom()

    def _on_stream_error(self, e: str):
        """Akış hatası: baloncuğa hatayı yaz, butonu geri aç."""
        if self._cur_bubble is not None:
            self._cur_bubble.set_text(f"❌  Hata: {e}")
            self._cur_bubble = None
        self.btn_query.setEnabled(True)
        self.statusBar().showMessage(f"❌  {e[:100]}")

    # ── Dışa Aktarma ──────────────────────────────────────────

    def _copy_text(self, text: str):
        """Verilen metni panoya kopyalar."""
        QApplication.clipboard().setText(text)
        self.statusBar().showMessage("⧉  Panoya kopyalandı.")

    def _save_answer(self, question: str, answer: str, sources: list):
        """Tek bir soru-cevabı .md / .txt olarak kaydeder."""
        path, _ = QFileDialog.getSaveFileName(
            self, "Yanıtı Kaydet", "yanit.md",
            "Markdown (*.md);;Metin Dosyası (*.txt)"
        )
        if not path:
            return
        try:
            content = f"# Soru\n\n{question}\n\n# Yanıt\n\n{answer}\n"
            if sources:
                content += "\n# Kaynaklar\n\n"
                content += "\n".join(f"- {s}" for s in sources) + "\n"
            Path(path).write_text(content, encoding="utf-8")
            self.statusBar().showMessage(f"⭳  Kaydedildi: {Path(path).name}")
        except Exception as ex:
            self._err("Kaydetme Hatası", str(ex))

    def _results_as_text(self) -> str:
        """Son arama sonuçlarını düz metin/markdown tablosuna çevirir."""
        lines = ["| # | Kaynak | Benzerlik | İçerik |", "|---|---|---|---|"]
        for i, (doc, score) in enumerate(self._last_results):
            src = doc.metadata.get("source_file", "?")
            sim = max(0.0, 1.0 - score)
            preview = doc.page_content.strip().replace("\n", " ").replace("|", "/")[:200]
            lines.append(f"| {i+1} | {src} | {sim:.3f} | {preview} |")
        return "\n".join(lines)

    def _copy_results(self):
        """Arama sonuçlarını panoya kopyalar."""
        if not self._last_results:
            self.statusBar().showMessage("⚠️  Kopyalanacak sonuç yok.")
            return
        self._copy_text(self._results_as_text())

    def _save_results(self):
        """Arama sonuçlarını .md / .csv olarak kaydeder."""
        if not self._last_results:
            self.statusBar().showMessage("⚠️  Kaydedilecek sonuç yok.")
            return
        path, _ = QFileDialog.getSaveFileName(
            self, "Sonuçları Kaydet", "arama_sonuclari.md",
            "Markdown (*.md);;CSV (*.csv)"
        )
        if not path:
            return
        try:
            if path.lower().endswith(".csv"):
                import csv, io
                buf = io.StringIO()
                wtr = csv.writer(buf)
                wtr.writerow(["#", "Kaynak", "Benzerlik", "İçerik"])
                for i, (doc, score) in enumerate(self._last_results):
                    src = doc.metadata.get("source_file", "?")
                    sim = max(0.0, 1.0 - score)
                    preview = doc.page_content.strip().replace("\n", " ")[:300]
                    wtr.writerow([i + 1, src, f"{sim:.3f}", preview])
                Path(path).write_text(buf.getvalue(), encoding="utf-8-sig")
            else:
                Path(path).write_text(
                    "# Arama Sonuçları\n\n" + self._results_as_text() + "\n",
                    encoding="utf-8"
                )
            self.statusBar().showMessage(f"⭳  Kaydedildi: {Path(path).name}")
        except Exception as ex:
            self._err("Kaydetme Hatası", str(ex))

    # ── Semantik Arama ────────────────────────────────────────

    def _run_search(self):
        """LLM'siz semantik benzerlik aramasını başlatır."""
        if not self._ready():
            return
        q = self.s_input.text().strip()
        if not q:
            self.statusBar().showMessage("⚠️  Arama metni boş olamaz.")
            return
        if self.pipeline.get_stats()["total_chunks"] == 0:
            self._err("Boş Veritabanı", "Önce en az bir belge indexleyin.")
            return

        self.tbl.setRowCount(0)
        self.btn_search.setEnabled(False)
        self.statusBar().showMessage("🔎  Aranıyor...")

        w = SearchWorker(self.pipeline, q, self.s_k.value())
        w.done.connect(self._show_results)
        w.error.connect(lambda e: (
            self._err("Arama Hatası", e),
            self.btn_search.setEnabled(True)
        ))
        self._keep(w)
        w.start()

    def _show_results(self, results: list):
        """Arama sonuçlarını tabloya yazar, benzerlik skorunu renklendirir."""
        self._last_results = results          # dışa aktarma için sakla
        self.tbl.setRowCount(0)
        for i, (doc, score) in enumerate(results):
            r = self.tbl.rowCount()
            self.tbl.insertRow(r)

            # Sıra numarası
            self.tbl.setItem(r, 0, QTableWidgetItem(str(i + 1)))

            # Kaynak dosya adı
            src = doc.metadata.get("source_file", "?")
            self.tbl.setItem(r, 1, QTableWidgetItem(src))

            # Benzerlik skoru: ChromaDB L2 uzaklığını 0-1 aralığına çevir
            # (normalize edilmiş vektörler için yaklaşım: sim ≈ 1 - distance)
            sim  = max(0.0, 1.0 - score)
            s_it = QTableWidgetItem(f"{sim:.3f}")
            s_it.setTextAlignment(Qt.AlignmentFlag.AlignCenter)
            # Renk kodu: yeşil > 0.65, sarı > 0.35, kırmızı ≤ 0.35
            color = (
                self._theme["success"] if sim > 0.65 else
                self._theme["warning"] if sim > 0.35 else
                self._theme["error"]
            )
            s_it.setForeground(QColor(color))
            self.tbl.setItem(r, 2, s_it)

            # İçerik önizlemesi (ilk 160 karakter)
            preview = doc.page_content.strip().replace("\n", " ")[:160] + "…"
            self.tbl.setItem(r, 3, QTableWidgetItem(preview))
            self.tbl.setRowHeight(r, 42)

        self.btn_search.setEnabled(True)
        self.statusBar().showMessage(f"✅  {len(results)} sonuç bulundu.")

    # ── Yardımcı Metodlar ─────────────────────────────────────

    def _refresh(self):
        """Chunk sayacı ve sidebar dosya listesini ChromaDB'den günceller.
        Her dosya, tek tek silme butonlu bir FileRow olarak gösterilir."""
        if not self.pipeline:
            return

        # Toplam chunk sayısını göster
        self.lbl_count.setText(str(self.pipeline.get_stats()["total_chunks"]))

        # Dosya başına chunk sayısıyla birlikte listele
        try:
            counts = self.pipeline.list_files()   # {"rapor.pdf": 42, ...}
            self.file_list.clear()
            for fname, n in counts.items():
                row  = FileRow(fname, n, self._confirm_delete_file)
                item = QListWidgetItem()
                item.setSizeHint(QSize(0, 42))
                item.setFlags(Qt.ItemFlag.NoItemFlags)  # satır kapsayıcı; tıklama ✕'e gider
                self.file_list.addItem(item)
                self.file_list.setItemWidget(item, row)
            # Boş durum ipucu
            if not counts:
                empty = QListWidgetItem("Henüz belge eklenmedi")
                empty.setFlags(Qt.ItemFlag.NoItemFlags)
                empty.setForeground(QColor(self._theme["text_muted"]))
                self.file_list.addItem(empty)
        except Exception:
            pass  # Koleksiyon henüz boşsa sessizce geç

    def _confirm_delete_file(self, source_file: str):
        """Bir dosyayı silmeden önce onay alır, sonra arka planda siler."""
        if not self._ready():
            return
        reply = QMessageBox.question(
            self, "Dosyayı sil?",
            f"'{source_file}' dosyasına ait tüm parçalar (chunk) kalıcı olarak "
            f"silinecek.\nDiğer belgeler etkilenmez.\n\nDevam edilsin mi?",
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.Cancel
        )
        if reply != QMessageBox.StandardButton.Yes:
            return

        self.statusBar().showMessage(f"🗑  '{source_file}' siliniyor...")
        self._busy(True)
        w = DeleteWorker(self.pipeline, source_file)
        w.done.connect(lambda nm, n: (
            self.statusBar().showMessage(f"🗑  '{nm}' silindi  •  {n} chunk kaldırıldı."),
            self._refresh(),
            self._busy(False),
        ))
        w.error.connect(lambda e: (
            self._err("Silme Hatası", e),
            self._busy(False),
        ))
        self._keep(w)
        w.start()

    def _busy(self, busy: bool):
        """Meşgul durumunda sorgu ve arama butonlarını devre dışı bırakır."""
        self.btn_query.setEnabled(not busy)
        self.btn_search.setEnabled(not busy)

    def _ready(self) -> bool:
        """Pipeline hazır değilse görünür uyarı kutusu gösterir ve False döndürür."""
        if not self.pipeline:
            QMessageBox.warning(
                self,
                "Model Hazır Değil",
                "Embedding modeli henüz yüklenmedi veya başlatılırken bir hata oluştu.\n\n"
                "• Model ilk yüklemede 3-8 saniye sürebilir — lütfen bekleyin.\n"
                "• Kırmızı hata diyaloğu gördüyseniz uygulamayı yeniden başlatın.\n"
                "• Sorun devam ederse startup_error.log dosyasını inceleyin."
            )
            return False
        return True

    def _err(self, title: str, msg: str):
        """Hata iletişim kutusu gösterir — tam traceback scrollable alanda."""
        from PyQt6.QtWidgets import QDialog, QVBoxLayout, QTextEdit, QPushButton
        dlg = QDialog(self)
        dlg.setWindowTitle(f"❌  {title}")
        dlg.resize(640, 360)
        v = QVBoxLayout(dlg)
        txt = QTextEdit()
        txt.setReadOnly(True)
        txt.setPlainText(msg)
        txt.setStyleSheet("font-family: monospace; font-size: 12px;")
        v.addWidget(txt)
        btn = QPushButton("Kapat")
        btn.clicked.connect(dlg.accept)
        v.addWidget(btn)
        dlg.exec()
        self.statusBar().showMessage(f"❌  {msg.splitlines()[0][:120]}")

    def _keep(self, w: QThread):
        """
        Worker referansını listede tutar → Python GC worker'ı yok etmesin.
        Worker bitince listeden çıkarılır.
        """
        self._workers.append(w)
        w.finished.connect(
            lambda: self._workers.remove(w) if w in self._workers else None
        )

    # ── Tema Geçişi ───────────────────────────────────────────

    def _toggle_theme(self):
        """Dark ↔ Light tema arasında geçiş yapar."""
        self._dark = not self._dark
        self._apply_theme()

    def _apply_theme(self):
        """Aktif temaya göre QSS'i uygular ve toggle butonunu günceller."""
        self._theme = DARK if self._dark else LIGHT
        # Tüm uygulamaya yeni stil sayfasını uygula
        QApplication.instance().setStyleSheet(make_qss(self._theme))
        self.btn_theme.setText(
            "☀️  Açık Tema" if self._dark else "🌙  Koyu Tema"
        )


# ════════════════════════════════════════════════════════════
# §5  GİRİŞ NOKTASI
# ════════════════════════════════════════════════════════════

def main():
    app = QApplication(sys.argv)
    # Fusion stili QSS'in tüm platformlarda (Windows/Mac/Linux)
    # tutarlı görünmesini sağlar
    app.setStyle("Fusion")

    win = MainWindow()
    win.show()
    sys.exit(app.exec())


if __name__ == "__main__":
    main()
