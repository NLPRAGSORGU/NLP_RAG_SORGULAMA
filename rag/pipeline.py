# ============================================================
# rag/pipeline.py  —  RAG Pipeline Çekirdeği
# ============================================================
# Bu modül üç ana aşamayı bir araya getirir:
#
#   1. INDEXLEME  : Belgeleri chunk'lara böl → embed et → ChromaDB'ye kaydet
#   2. ARAMA      : Sorguyu embed et → ChromaDB'de benzer chunk'ları bul
#   3. ÜRETME     : Bulunan chunk'ları bağlam olarak Ollama/gemma3:4b'ye ver
#                   ve Türkçe yanıt üret
#
# ⚠ LangChain 0.2+ Değişiklikleri:
#   • langchain.chains     → kaldırıldı  → LCEL (| pipe) zinciri kullanılıyor
#   • langchain.prompts    → kaldırıldı  → langchain_core.prompts kullanılıyor
#   • langchain.text_splitter → kaldırıldı → langchain_text_splitters kullanılıyor
#   Tüm stabil importlar artık langchain_core.* altında.
# ============================================================

import os
import shutil
from typing import Dict, List, Tuple

# ⚠ ÖNEMLİ: chromadb / jsonschema import edilmeden ÖNCE çalışmalı.
# 'rfc3987_syntax' kaynaklı açılış çökmesini engelleyen uyumluluk kalkanı.
from rag import _compat  # noqa: F401

from langchain_text_splitters import RecursiveCharacterTextSplitter
from langchain_community.embeddings import HuggingFaceEmbeddings
from langchain_community.vectorstores import Chroma
from langchain_ollama import OllamaLLM
# langchain_core: stabil, geriye dönük uyumlu temel paket
from langchain_core.prompts import PromptTemplate
from langchain_core.output_parsers import StrOutputParser
from langchain_core.documents import Document

from rag.loader import load_document, load_directory

# ── Sabitler ──────────────────────────────────────────────
CHROMA_PATH     = "chroma_db"
EMBEDDING_MODEL = "paraphrase-multilingual-MiniLM-L12-v2"
OLLAMA_MODEL    = "gemma3:4b"
CHUNK_SIZE      = 1000
CHUNK_OVERLAP   = 150

# Minimum benzerlik eşiği (0.0 - 1.0 arası).
# Bu değerin ALTINDA kalan chunk'lar bağlama dahil EDİLMEZ.
# → Alakasız belgelerden gelen düşük skorlu chunk'ları filtreler.
# → Örnek: 0.30 = "%30'dan az benzer olanları at"
SCORE_THRESHOLD = 0.30
# ──────────────────────────────────────────────────────────


class RAGPipeline:
    """
    RAG pipeline'ının tamamını yöneten sınıf.

    Kullanım:
        pipeline = RAGPipeline()
        pipeline.index_file("rapor.pdf")
        result   = pipeline.query("Projenin bütçesi nedir?")
        print(result["answer"])
        print(result["sources"])
    """

    def __init__(self):
        # ── 1. Embedding modeli ──────────────────────────
        # İlk çalıştırmada model dosyaları (~120 MB) indirilir;
        # sonraki çalıştırmalarda HuggingFace cache'inden yüklenir.
        self.embeddings = HuggingFaceEmbeddings(
            model_name=EMBEDDING_MODEL,
            model_kwargs={"device": "cpu"},
            encode_kwargs={"normalize_embeddings": True},
        )

        # ── 2. ChromaDB vektör deposu ────────────────────
        # persist_directory sayesinde uygulama kapansa bile veriler diskte kalır.
        self.vector_store = Chroma(
            persist_directory=CHROMA_PATH,
            embedding_function=self.embeddings,
            collection_name="rag_documents",
        )

        # ── 3. LLM — Ollama / gemma3:4b ─────────────────
        # Ollama'nın yerel REST sunucusuna (http://localhost:11434) bağlanır.
        self.llm = OllamaLLM(
            model=OLLAMA_MODEL,
            temperature=0.1,  # düşük = tutarlı, gerçeğe yakın yanıtlar
        )

        # ── 4. Metin parçalayıcı ─────────────────────────
        # Önce paragraf sınırlarından, sonra satır sonlarından, en son
        # kelime boşluklarından böler. Cümle ortasından kesmemeye çalışır.
        self.text_splitter = RecursiveCharacterTextSplitter(
            chunk_size=CHUNK_SIZE,
            chunk_overlap=CHUNK_OVERLAP,
            separators=["\n\n", "\n", ". ", "! ", "? ", " ", ""],
        )

    # ── INDEXLEME ─────────────────────────────────────────

    def index_file(self, file_path: str) -> int:
        """Tek dosyayı okur, parçalar ve ChromaDB'ye ekler."""
        documents = load_document(file_path)
        chunks    = self.text_splitter.split_documents(documents)
        self.vector_store.add_documents(chunks)
        return len(chunks)

    def index_directory(self, directory_path: str) -> Dict[str, int]:
        """Dizindeki tüm desteklenen dosyaları indexler."""
        documents = load_directory(directory_path)
        if not documents:
            return {"total_docs": 0, "total_chunks": 0}

        chunks = self.text_splitter.split_documents(documents)
        self.vector_store.add_documents(chunks)
        return {"total_docs": len(documents), "total_chunks": len(chunks)}

    # ── ARAMA (LLM'siz) ───────────────────────────────────

    def search(self, query: str, k: int = 5) -> List[Tuple[Document, float]]:
        """
        Saf semantik benzerlik araması — LLM kullanmaz, çok hızlıdır.
        Döndürür: [(Document, uzaklık_skoru), ...]
        Düşük skor → daha iyi eşleşme (L2 uzaklığı).
        """
        return self.vector_store.similarity_search_with_score(query, k=k)

    # ── SORU-CEVAP (LCEL zinciri ile) ─────────────────────

    # Prompt şablonu tek yerde tanımlı; hem normal hem akışlı (stream)
    # yanıt aynı kuralları kullanır. Kurallar halüsinasyonu azaltır.
    _PROMPT = PromptTemplate.from_template(
        """Sen yardımcı bir belge asistanısın.
Aşağıdaki bağlam bilgisini kullanarak soruyu YALNIZCA Türkçe olarak yanıtla.

KURALLAR:
- Cevabını sadece aşağıdaki bağlama dayandır.
- Bağlamda bilgi yoksa: "Bu bilgi mevcut belgelerde bulunamadı." de.
- Tahmin veya varsayımda bulunma.

Bağlam:
{context}

Soru: {question}

Yanıt:"""
    )

    def retrieve(self, question: str, k: int = 5) -> Dict:
        """
        Sadece GERİ GETİRME (retrieval) adımı — LLM çağırmaz.

        İlgili chunk'ları ChromaDB'den çeker, benzerlik eşiğiyle filtreler
        ve LLM'e verilecek bağlam metnini hazırlar. Hem normal query()
        hem de akışlı yanıt bu metodu paylaşır.

        Returns:
            dict: {
                "context", "source_documents", "sources",
                "source_scores", "chunks_used", "chunks_requested"
            }
        """
        # similarity_search_with_score; her chunk için (Document, L2_uzaklık)
        # döndürür. Normalize edilmiş vektörlerde: benzerlik ≈ 1 - uzaklık.
        raw_results: List[Tuple[Document, float]] = (
            self.vector_store.similarity_search_with_score(question, k=k)
        )

        # Eşik filtresi: benzerlik SCORE_THRESHOLD altındaki chunk'ları at.
        filtered = [
            (doc, score)
            for doc, score in raw_results
            if (1.0 - score) >= SCORE_THRESHOLD
        ]
        # Hiçbiri geçemezse en azından en iyi 1 chunk'ı al.
        if not filtered:
            filtered = raw_results[:1]

        source_documents = [doc for doc, _ in filtered]
        context = "\n\n".join(doc.page_content for doc in source_documents)

        # Tekrarsız kaynak dosya listesi
        sources: List[str] = []
        for doc in source_documents:
            src = doc.metadata.get("source_file", "Bilinmiyor")
            if src not in sources:
                sources.append(src)

        # Kaynak başına en yüksek benzerlik skoru (UI rozetleri için)
        source_scores: Dict[str, float] = {}
        for doc, score in filtered:
            fname = doc.metadata.get("source_file", "?")
            # L2 uzaklığı 1'i geçince benzerlik negatife düşebilir; 0'a kırp.
            sim   = round(max(0.0, 1.0 - score), 3)
            if fname not in source_scores or sim > source_scores[fname]:
                source_scores[fname] = sim

        return {
            "context"         : context,
            "source_documents": source_documents,
            "sources"         : sources,
            "source_scores"   : source_scores,
            "chunks_used"     : len(source_documents),
            "chunks_requested": k,
        }

    def stream_answer(self, question: str, context: str):
        """
        Yanıtı TOKEN TOKEN akıtan bir üreteç (generator).

        Kullanım:
            ctx = pipeline.retrieve(soru, k)
            for parca in pipeline.stream_answer(soru, ctx["context"]):
                ekrana_ekle(parca)

        OllamaLLM.stream() altında /api/generate akışını kullanır;
        böylece yanıt beklemeden, oluştukça ekranda belirir.
        """
        chain = self._PROMPT | self.llm | StrOutputParser()
        for token in chain.stream({"context": context, "question": question}):
            yield token

    def query(self, question: str, k: int = 5) -> Dict:
        """
        Tek seferde (akışsız) RAG yanıtı. retrieve() + LLM çağrısı.

        Returns:
            dict: { "answer", "sources", "source_documents",
                    "source_scores", "chunks_used", "chunks_requested" }
        """
        ctx = self.retrieve(question, k=k)
        chain  = self._PROMPT | self.llm | StrOutputParser()
        answer = chain.invoke(
            {"context": ctx["context"], "question": question}
        )
        return {
            "answer"          : answer,
            "sources"         : ctx["sources"],
            "source_documents": ctx["source_documents"],
            "source_scores"   : ctx["source_scores"],
            "chunks_used"     : ctx["chunks_used"],
            "chunks_requested": ctx["chunks_requested"],
        }

    # ── YÖNETİM ───────────────────────────────────────────

    def get_stats(self) -> Dict:
        """ChromaDB'deki toplam chunk sayısını döndürür."""
        count = self.vector_store._collection.count()
        return {"total_chunks": count}

    def list_files(self) -> Dict[str, int]:
        """
        İndexlenmiş her benzersiz dosyayı ve o dosyaya ait chunk sayısını
        döndürür.  Örn: {"rapor.pdf": 42, "notlar.md": 7}

        Sidebar dosya listesini ve "tek tek silme" özelliğini besler.
        """
        try:
            res = self.vector_store._collection.get(include=["metadatas"])
        except Exception:
            return {}

        counts: Dict[str, int] = {}
        for meta in res.get("metadatas", []) or []:
            name = (meta or {}).get("source_file")
            if name:
                counts[name] = counts.get(name, 0) + 1
        # Alfabetik sıralı dön
        return dict(sorted(counts.items()))

    def delete_file(self, source_file: str) -> int:
        """
        Tek bir dosyaya ait TÜM chunk'ları ChromaDB'den siler.
        Diğer dosyalara dokunmaz.

        Args:
            source_file: Silinecek dosyanın adı (örn. "rapor.pdf").

        Returns:
            int: Silinen chunk sayısı.
        """
        col = self.vector_store._collection
        # Önce kaç chunk silineceğini öğren (geri bildirim için)
        try:
            before = col.get(where={"source_file": source_file})
            n = len(before.get("ids", []) or [])
        except Exception:
            n = 0

        if n == 0:
            return 0

        # Metadata filtresiyle hedefli silme
        col.delete(where={"source_file": source_file})
        return n

    def clear_all(self) -> None:
        """Tüm indexlenmiş verileri kalıcı olarak siler."""
        if os.path.exists(CHROMA_PATH):
            shutil.rmtree(CHROMA_PATH)

        # Boş veritabanıyla yeniden başlat
        self.vector_store = Chroma(
            persist_directory=CHROMA_PATH,
            embedding_function=self.embeddings,
            collection_name="rag_documents",
        )
