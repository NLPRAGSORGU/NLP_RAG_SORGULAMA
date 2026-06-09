# 🔍 RAG Belge Asistanı

Belgelerinizi (PDF, Word, Markdown, metin) yerel olarak indeksleyip, **tamamen
kendi bilgisayarınızda çalışan** bir yapay zekâ ile Türkçe soru sorabileceğiniz
bir masaüstü uygulamasıdır. Hiçbir veri buluta gönderilmez.

Uygulama; **RAG (Retrieval-Augmented Generation)** mimarisini kullanır:
belgeleriniz parçalara (chunk) ayrılır, anlamsal olarak vektörleştirilip yerel
bir veritabanında saklanır; sorduğunuzda en alakalı parçalar bulunur ve yerel
bir dil modeline (Ollama / `gemma3:4b`) bağlam olarak verilerek yanıt üretilir.

---

## ✨ Özellikler

- **Çok formatlı belge desteği:** `.pdf`, `.docx`, `.md`, `.txt`
- **Sürükle-bırak** ile veya butonla dosya/klasör ekleme
- **Sohbet tarzı LLM sorgulama:** yanıtlar token token (akışlı) gelir, soru-cevap geçmişi ekranda birikir
- **Semantik arama:** LLM kullanmadan, hızlı benzerlik araması (skorlu tablo)
- **Tek tek dosya silme:** her belgeyi ayrı ayrı kaldırma veya tüm veritabanını temizleme
- **Dışa aktarma:** yanıtları (`.md`/`.txt`) ve arama sonuçlarını (`.md`/`.csv`) kaydetme veya panoya kopyalama
- **Kaynak gösterimi:** her yanıtın hangi belgeden, ne benzerlikle geldiğini gösteren rozetler
- **Modern arayüz:** koyu/açık tema, gradyanlı tasarım
- **%100 yerel ve çevrimdışı** (ilk kurulum indirmeleri hariç)

---

## 📋 Gereksinimler

### Çalıştırmak için (her kullanıcı)

| Gereksinim | Açıklama |
|---|---|
| **Ollama** | Yerel dil modeli sunucusu. [ollama.com/download](https://ollama.com/download) adresinden indirin. |
| **gemma3:4b modeli** | Kurduktan sonra bir kez: `ollama pull gemma3:4b` (~3 GB) |
| İnternet (ilk açılış) | Türkçe embedding modeli (~120 MB) ilk çalıştırmada indirilir. |

> ℹ️ **Not:** "Dosya Ekle", "Klasör Ekle" ve "Semantik Arama" için Ollama
> gerekmez. Ollama yalnızca **"Sorgula (LLM)"** sekmesindeki yapay zekâ
> yanıtları için gereklidir.

### Geliştirmek için (kaynaktan çalıştırma)

- Python 3.11 (önerilir)
- `requirements.txt` içindeki paketler

---

## 🚀 Kurulum

### A) Son kullanıcı — Hazır sürüm (önerilen)

1. [Releases](../../releases) sayfasından en güncel
   `RAGAsistan-Windows-portable-vX.Y.Z.zip` dosyasını indirin.
2. ZIP'i bir klasöre çıkarın (**tüm klasörü** birlikte tutun).
3. Klasördeki `BURADAN_BASLA_OKU.txt` dosyasını okuyun (Ollama kurulumu).
4. `RAGAsistan.exe` dosyasına çift tıklayın.

### B) Geliştirici — Kaynaktan çalıştırma

```bash
# 1) Depoyu klonlayın
git clone https://github.com/NLPRAGSORGU/NLP_RAG_SORGULAMA.git
cd NLP_RAG_SORGULAMA

# 2) (Önerilir) sanal ortam
python -m venv .venv
.venv\Scripts\activate        # Windows

# 3) Bağımlılıkları kurun
pip install -r requirements.txt

# 4) Ollama'yı kurun ve modeli çekin (bkz. Gereksinimler)
ollama pull gemma3:4b

# 5) Uygulamayı başlatın
python app.py
```

---

## 🖥️ Kullanım

1. **Belge ekleyin:** Sol panelden "Dosya Ekle" / "Klasör Ekle" ya da listeye sürükleyip bırakın.
2. **Sorgulayın (LLM):** "Sorgula" sekmesine sorunuzu yazıp **Enter**'a basın
   (Shift+Enter = yeni satır). Yanıt akışlı gelir, altında kaynaklar ve
   Kopyala/Kaydet butonları belirir.
3. **Semantik arama:** "Semantik Ara" sekmesinde anahtar kelime/cümle ile
   LLM'siz, hızlı benzerlik araması yapın; sonuçları kaydedin.
4. **Belge silme:** Sol listede her dosyanın yanındaki **✕** ile tek tek,
   veya "Veritabanını Temizle" ile tümünü silin.

### Komut satırı (opsiyonel)

Aynı pipeline'ı kullanan bir CLI de mevcuttur:

```bash
python main.py index  --path belge.pdf
python main.py query  "Projenin bütçesi nedir?"
python main.py search "anahtar kelime"
python main.py info
python main.py clear
```

---

## 📦 .exe ve taşınabilir ZIP oluşturma

```bash
# 1) .exe derle  ->  dist/RAGAsistan/RAGAsistan.exe
python build.py

# 2) Taşınabilir ZIP oluştur  ->  RAGAsistan-Windows-portable-vX.Y.Z.zip
python package.py
```

`package.py`, paketi temiz bir veritabanıyla hazırlar (sizin belgeleriniz
pakete dahil edilmez) ve son kullanıcı için bir bilgilendirme notu ekler.
Oluşan ZIP'i **GitHub Releases** sayfasına yükleyin.

---

## 🔖 Yeni sürüm yayınlama (GitHub)

```bash
# Kaynak kodu gönder
git add .
git commit -m "Sürüm 1.0.0"
git push origin Main
```

Ardından GitHub'da: **Releases → Draft a new release → tag oluştur
(örn. `v1.0.0`) → `RAGAsistan-Windows-portable-v1.0.0.zip` dosyasını
"Attach binaries" ile yükle → Publish.**

> Büyük çıktı klasörleri (`dist/`, `build/`) ve veritabanı (`chroma_db/`)
> `.gitignore` ile depodan dışlanmıştır; bunlar depoya değil, Releases'e gider.

---

## 🛠️ Sorun giderme

| Belirti | Çözüm |
|---|---|
| LLM yanıtı yerine "Hata: ... Connection refused" | Ollama açık değil. Ollama uygulamasını başlatın. |
| "model 'gemma3:4b' not found" | Modeli indirin: `ollama pull gemma3:4b` |
| İlk açılış yavaş / takılı | Embedding modeli (~120 MB) indiriliyor; internet bağlantısını kontrol edin. |
| Uygulama açılıyor ama tuşlar çalışmıyor | Sol altta/`startup_error.log` dosyasındaki hatayı kontrol edin. |
| `.exe` başka PC'de çalışmıyor | O bilgisayarda da Ollama + `gemma3:4b` kurulu olmalı; klasörün tamamını taşıyın. |

---

## 🗂️ Proje yapısı

```
NLPproje/
├─ app.py              # Masaüstü arayüz (PyQt6)
├─ main.py             # Komut satırı arayüzü (CLI)
├─ rag/
│  ├─ pipeline.py      # RAG çekirdeği: indeksleme, arama, yanıt
│  ├─ loader.py        # PDF/DOCX/MD/TXT okuyucular
│  └─ _compat.py       # Açılış uyumluluk kalkanı
├─ requirements.txt    # Python bağımlılıkları
├─ build.py            # PyInstaller ile .exe derleme
├─ package.py          # Taşınabilir ZIP oluşturma
├─ RAGAsistan.spec     # PyInstaller paketleme yapılandırması
└─ check_deps.py       # Bağımlılık kontrol aracı
```

---

## 🧠 Kullanılan teknolojiler

LangChain · ChromaDB · sentence-transformers
(`paraphrase-multilingual-MiniLM-L12-v2`) · Ollama (`gemma3:4b`) · PyQt6

---

## 📄 Lisans

Bu proje için henüz bir lisans belirlenmemiştir. Aksi belirtilmedikçe tüm
hakları saklıdır. Kullanım/katkı koşulları için lütfen depo sahibiyle
iletişime geçin.
