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
from pathlib import Path
from typing import List

from PyQt6.QtWidgets import (
    QApplication, QMainWindow, QWidget, QVBoxLayout, QHBoxLayout,
    QSplitter, QTabWidget, QLabel, QPushButton, QTextEdit, QLineEdit,
    QListWidget, QTableWidget, QTableWidgetItem,
    QFileDialog, QFrame, QHeaderView, QMessageBox, QSpinBox,
)
from PyQt6.QtCore import Qt, QThread, pyqtSignal, QTimer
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
    "accent":    "#00d4aa", "text":      "#e8eaf6", "text_muted":"#7c85c2",
    "success":   "#00e676", "error":     "#ff5252", "warning":   "#ffab40",
    "input_bg":  "#0d0f1c", "scrollbar": "#2d3060", "tag_bg":    "#1e2145",
}

LIGHT = {
    "bg":        "#f0f2f8", "surface":   "#ffffff", "surface2":  "#e9ecf5",
    "border":    "#d1d6ea", "primary":   "#5c6bc0", "primary_h": "#4a57b0",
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

    /* Üst başlık çubuğu */
    #topbar  {{
        background: {t['surface']};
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

    /* ── Butonlar ── */
    QPushButton {{
        background: {t['primary']}; color: white; border: none;
        border-radius: 8px; padding: 9px 18px;
        font-weight: 600; min-height: 36px;
    }}
    QPushButton:hover    {{ background: {t['primary_h']}; }}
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
        v.setContentsMargins(18, 18, 18, 18)
        v.setSpacing(12)

        # Soru yazma alanı
        lbl_q = QLabel("SORUNUZU YAZIN")
        lbl_q.setObjectName("sec")
        v.addWidget(lbl_q)

        self.q_input = QTextEdit()
        self.q_input.setPlaceholderText(
            "Örnek: Projenin ana hedefleri nelerdir?  /  Finansal sonuçlar neler?"
        )
        self.q_input.setMaximumHeight(100)
        v.addWidget(self.q_input)

        # Kontrol satırı: k değeri + sorgula butonu
        ctrl = QHBoxLayout()
        ctrl.addWidget(QLabel("Bağlam chunk (k):"))

        # k: kaç chunk bağlam olarak kullanılacak (1-20)
        self.q_k = QSpinBox()
        self.q_k.setRange(1, 20)
        self.q_k.setValue(5)
        ctrl.addWidget(self.q_k)
        ctrl.addStretch()

        self.btn_query = QPushButton("🤖  Sorgula")
        self.btn_query.setMinimumWidth(140)
        self.btn_query.clicked.connect(self._run_query)
        ctrl.addWidget(self.btn_query)
        v.addLayout(ctrl)

        # Ayırıcı
        sep = QFrame()
        sep.setFrameShape(QFrame.Shape.HLine)
        v.addWidget(sep)

        # Yanıt gösterme alanı (read-only)
        lbl_a = QLabel("YANIT")
        lbl_a.setObjectName("sec")
        v.addWidget(lbl_a)

        self.answer_box = QTextEdit()
        self.answer_box.setReadOnly(True)
        self.answer_box.setPlaceholderText("LLM yanıtı burada görünecek...")
        v.addWidget(self.answer_box, stretch=1)

        # Kaynak dosya etiketleri (dinamik olarak eklenir/silinir)
        self.src_widget = QWidget()
        self.src_layout = QHBoxLayout(self.src_widget)
        self.src_layout.setContentsMargins(0, 4, 0, 0)
        self.src_layout.setSpacing(8)
        v.addWidget(self.src_widget)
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

        # Sonuç tablosu: 4 sütun
        lbl_r = QLabel("SONUÇLAR")
        lbl_r.setObjectName("sec")
        v.addWidget(lbl_r)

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
        w.error.connect(lambda e: (
            self._err("Başlatma Hatası", e),
            self._busy(False)
        ))
        self._keep(w)
        w.start()

    def _on_ready(self, pipeline):
        """Pipeline hazır olduğunda: istatistikleri ve dosya listesini yükle."""
        self.pipeline = pipeline
        self._busy(False)
        self.statusBar().showMessage("✅  Model hazır. Dosya yükleyebilirsiniz.")
        self._refresh()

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

    def _run_query(self):
        """RAG + LLM zincirini başlatır."""
        if not self._ready():
            return
        q = self.q_input.toPlainText().strip()
        if not q:
            self.statusBar().showMessage("⚠️  Soru boş olamaz.")
            return
        if self.pipeline.get_stats()["total_chunks"] == 0:
            self._err("Boş Veritabanı", "Önce en az bir belge indexleyin.")
            return

        self.answer_box.setPlainText("⏳  Yanıt oluşturuluyor, lütfen bekleyin...")
        self._clear_sources()
        self.btn_query.setEnabled(False)
        self.statusBar().showMessage("🤖  Ollama / gemma3:4b çalışıyor...")

        w = QueryWorker(self.pipeline, q, self.q_k.value())
        w.done.connect(self._show_answer)
        w.error.connect(lambda e: (
            self.answer_box.setPlainText(f"❌  Hata: {e}"),
            self.btn_query.setEnabled(True),
            self.statusBar().showMessage(f"❌  {e[:100]}")
        ))
        self._keep(w)
        w.start()

    def _show_answer(self, result: dict):
        """LLM yanıtını ve kaynak etiketlerini gösterir."""
        self.answer_box.setPlainText(result["answer"])
        self._clear_sources()

        sources       = result.get("sources", [])
        source_scores = result.get("source_scores", {})
        chunks_used   = result.get("chunks_used", "?")
        chunks_req    = result.get("chunks_requested", "?")

        if sources:
            lbl = QLabel("📄 Kaynaklar:")
            lbl.setObjectName("hint")
            self.src_layout.addWidget(lbl)

            for s in sources:
                # Benzerlik skoru varsa etikette göster
                score = source_scores.get(s)
                score_txt = f"  {score:.0%}" if score is not None else ""
                # Skora göre etiket rengi: yeşil yüksek, sarı orta
                if score is not None and score >= 0.65:
                    border_color = self._theme["success"]
                elif score is not None and score >= 0.35:
                    border_color = self._theme["warning"]
                else:
                    border_color = self._theme["border"]

                tag = QLabel(f"  {s}{score_txt}  ")
                tag.setStyleSheet(
                    f"background:{self._theme['tag_bg']};"
                    f"color:{self._theme['primary']};"
                    f"border:1.5px solid {border_color};"
                    "border-radius:10px; padding:3px 8px; font-size:12px;"
                )
                self.src_layout.addWidget(tag)

            self.src_layout.addStretch()

        # Durum çubuğunda kaç chunk kullanıldığını göster
        self.btn_query.setEnabled(True)
        self.statusBar().showMessage(
            f"✅  Yanıt hazır  •  {chunks_used}/{chunks_req} chunk kullanıldı  •  "
            f"Kaynak: {', '.join(sources) if sources else '—'}"
        )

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
        """Chunk sayacı ve sidebar dosya listesini ChromaDB'den günceller."""
        if not self.pipeline:
            return

        # Toplam chunk sayısını göster
        self.lbl_count.setText(str(self.pipeline.get_stats()["total_chunks"]))

        # ChromaDB'deki benzersiz source_file değerlerini listele
        try:
            res   = self.pipeline.vector_store._collection.get(include=["metadatas"])
            files = sorted({
                m.get("source_file", "")
                for m in res.get("metadatas", [])
                if m.get("source_file")
            })
            self.file_list.clear()
            icons = {".pdf": "📕", ".docx": "📘", ".md": "📗", ".txt": "📄"}
            for f in files:
                ico = icons.get(Path(f).suffix.lower(), "📄")
                self.file_list.addItem(f"{ico}  {f}")
        except Exception:
            pass  # Koleksiyon henüz boşsa sessizce geç

    def _clear_sources(self):
        """Kaynak etiketi widget'larını temizler."""
        while self.src_layout.count():
            item = self.src_layout.takeAt(0)
            if item.widget():
                item.widget().deleteLater()

    def _busy(self, busy: bool):
        """Meşgul durumunda sorgu ve arama butonlarını devre dışı bırakır."""
        self.btn_query.setEnabled(not busy)
        self.btn_search.setEnabled(not busy)

    def _ready(self) -> bool:
        """Pipeline hazır değilse uyarı gösterir ve False döndürür."""
        if not self.pipeline:
            self.statusBar().showMessage("⚠️  Model henüz hazır değil, lütfen bekleyin.")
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

# ════════════════════════════════════════════════════════════
# §5  GİRİŞ NOKTASI
# ════════════════════════════════════════════════════════════

def main():
    app = QApplication(sys.argv)
    app.setStyle("Fusion")
    win = MainWindow()
    win.show()
    sys.exit(app.exec())


if __name__ == "__main__":
    main()
