#!/usr/bin/env python3
# ============================================================
# main.py  —  RAG NLP Projesi CLI Arayüzü
# ============================================================
# Kullanım:
#   python main.py index  --path <dosya_veya_dizin>
#   python main.py query  "Sorunuz buraya"  [--k 5] [-v]
#   python main.py search "anahtar kelime"  [--k 5]
#   python main.py info
#   python main.py clear
#
# Komutlar:
#   index   → Belge(ler)i ChromaDB'ye indexle
#   query   → Soru sor, Ollama/gemma3:4b ile yanıt al
#   search  → LLM'siz semantik arama (hızlı benzerlik araması)
#   info    → Kaç chunk indexlendiğini göster
#   clear   → Tüm indexlenmiş verileri sil
# ============================================================

import argparse
import sys

from rich.console import Console
from rich.panel import Panel
from rich.table import Table
from rich.rule import Rule

# Rich konsol nesnesi — renkli çıktı için
console = Console()


# ── Yardımcı: Banner ──────────────────────────────────────

def print_banner():
    """Uygulama başlığını ekrana yazar."""
    console.print(
        Panel.fit(
            "[bold cyan]RAG Tabanlı NLP Belge Sorgulama[/bold cyan]\n"
            "[dim]ChromaDB · sentence-transformers · Ollama gemma3:4b[/dim]",
            border_style="cyan",
        )
    )


# ── Komut: index ──────────────────────────────────────────

def cmd_index(args):
    """
    Bir dosyayı veya dizini ChromaDB'ye indexler.
    Örnek: python main.py index --path docs/rapor.pdf
    """
    from pathlib import Path
    from rag.pipeline import RAGPipeline

    path = Path(args.path)
    if not path.exists():
        console.print(f"[red]✗ Hata: '{args.path}' bulunamadı.[/red]")
        sys.exit(1)

    pipeline = RAGPipeline()

    if path.is_file():
        # ── Tek dosya indexleme ──
        console.print(f"\n[yellow]⏳ '{path.name}' indexleniyor...[/yellow]")
        try:
            chunk_count = pipeline.index_file(str(path))
            console.print(
                f"[green]✓ Tamamlandı![/green] "
                f"[bold]{path.name}[/bold] → [cyan]{chunk_count} parça[/cyan] oluşturuldu."
            )
        except ValueError as e:
            console.print(f"[red]✗ {e}[/red]")
            sys.exit(1)

    elif path.is_dir():
        # ── Dizin indexleme ──
        console.print(f"\n[yellow]⏳ '{path}' dizini taranıyor...[/yellow]")
        result = pipeline.index_directory(str(path))
        if result["total_docs"] == 0:
            console.print("[yellow]⚠ Desteklenen belge bulunamadı.[/yellow]")
        else:
            console.print(
                f"[green]✓ Tamamlandı![/green] "
                f"[cyan]{result['total_docs']} belge[/cyan] / "
                f"[cyan]{result['total_chunks']} parça[/cyan] indexlendi."
            )
    else:
        console.print("[red]✗ Geçersiz yol.[/red]")
        sys.exit(1)


# ── Komut: query ──────────────────────────────────────────

def cmd_query(args):
    """
    Soruyu RAG pipeline'ına gönderir, Ollama ile yanıt üretir.
    Örnek: python main.py query "Projenin hedefleri nelerdir?" -v
    """
    from rag.pipeline import RAGPipeline

    pipeline = RAGPipeline()

    # ── İndexlenmiş veri var mı? ──
    stats = pipeline.get_stats()
    if stats["total_chunks"] == 0:
        console.print(
            "[red]✗ Henüz hiç belge indexlenmemiş.[/red] "
            "Önce [bold]python main.py index --path <dosya>[/bold] çalıştırın."
        )
        sys.exit(1)

    # Soruyu göster
    console.print(f"\n[bold cyan]❓ Soru:[/bold cyan] {args.question}\n")

    # Yanıt üretimi (LLM çağrısı biraz sürebilir)
    with console.status("[yellow]🤖 Yanıt oluşturuluyor (Ollama/gemma3:4b)...[/yellow]"):
        result = pipeline.query(args.question, k=args.k)

    # ── Yanıtı göster ──
    console.print(Panel(
        result["answer"],
        title="[bold green]Yanıt[/bold green]",
        border_style="green",
        padding=(1, 2),
    ))

    # ── Kaynak dosyaları göster ──
    if result["sources"]:
        console.print("\n[bold blue]📄 Kaynak Dosyalar:[/bold blue]")
        for i, src in enumerate(result["sources"], 1):
            console.print(f"   {i}. [cyan]{src}[/cyan]")

    # ── Verbose: Ham chunk'ları göster ──
    if args.verbose and result["source_documents"]:
        console.print(f"\n[bold magenta]🔍 Kullanılan Bağlam Parçaları (ilk 3):[/bold magenta]")
        for i, doc in enumerate(result["source_documents"][:3], 1):
            src  = doc.metadata.get("source_file", "?")
            text = doc.page_content.strip()
            # Uzun parçaları kısalt
            preview = (text[:400] + "\n[dim]...(devamı var)[/dim]") if len(text) > 400 else text
            console.print(Rule(f"Parça {i} — [cyan]{src}[/cyan]", style="magenta"))
            console.print(preview)
        console.print()


# ── Komut: search ─────────────────────────────────────────

def cmd_search(args):
    """
    LLM kullanmadan semantik benzerlik araması yapar.
    Hangi dosyada geçtiğini hızlıca bulmak için idealdir.
    Örnek: python main.py search "makine öğrenmesi" --k 8
    """
    from rag.pipeline import RAGPipeline

    pipeline = RAGPipeline()

    stats = pipeline.get_stats()
    if stats["total_chunks"] == 0:
        console.print("[red]✗ Veritabanı boş. Önce belge indexleyin.[/red]")
        sys.exit(1)

    with console.status(f"[yellow]🔎 '{args.query}' aranıyor...[/yellow]"):
        results = pipeline.search(args.query, k=args.k)

    if not results:
        console.print("[yellow]⚠ Sonuç bulunamadı.[/yellow]")
        return

    # ── Sonuçları tablo halinde göster ──
    table = Table(
        title=f'"{args.query}" için Semantik Arama Sonuçları',
        header_style="bold cyan",
        border_style="blue",
        show_lines=True,
    )
    table.add_column("#",          style="dim",    width=3)
    table.add_column("Dosya",      style="cyan",   min_width=15)
    table.add_column("Benzerlik",  style="yellow", width=12, justify="center")
    table.add_column("İçerik Önizlemesi", style="white", min_width=40)

    for i, (doc, score) in enumerate(results, 1):
        source  = doc.metadata.get("source_file", "Bilinmiyor")
        preview = doc.page_content.strip().replace("\n", " ")[:120] + "…"
        # ChromaDB L2 mesafesi döndürür; 0 = mükemmel eşleşme.
        # Okunabilirlik için 1 - score ile "benzerlik" gösterimi yapıyoruz
        # (bu bir yaklaşımdır, normalize edilmiş vektörler için geçerlidir).
        similarity = f"{max(0.0, 1.0 - score):.3f}"
        table.add_row(str(i), source, similarity, preview)

    console.print(table)
    console.print(
        f"\n[dim]Not: Benzerlik skoru 1.0'a yaklaştıkça ilgililik artar.[/dim]"
    )


# ── Komut: info ───────────────────────────────────────────

def cmd_info(args):
    """
    ChromaDB'deki mevcut durumu gösterir.
    """
    from rag.pipeline import RAGPipeline

    pipeline = RAGPipeline()
    stats    = pipeline.get_stats()

    console.print(Panel(
        f"[bold]Toplam indexlenmiş parça:[/bold] [cyan]{stats['total_chunks']}[/cyan]\n"
        f"[bold]Vektör deposu:[/bold]           [cyan]ChromaDB (yerel disk)[/cyan]\n"
        f"[bold]Embedding modeli:[/bold]         [cyan]paraphrase-multilingual-MiniLM-L12-v2[/cyan]\n"
        f"[bold]LLM:[/bold]                      [cyan]Ollama / gemma3:4b[/cyan]",
        title="[bold blue]📊 Veritabanı Bilgisi[/bold blue]",
        border_style="blue",
    ))


# ── Komut: clear ──────────────────────────────────────────

def cmd_clear(args):
    """
    Tüm indexlenmiş verileri kalıcı olarak siler.
    """
    from rag.pipeline import RAGPipeline

    console.print("[bold red]⚠ UYARI:[/bold red] Tüm indexlenmiş belgeler kalıcı olarak silinecek!")
    confirm = console.input("Emin misiniz? ([bold]evet[/bold]/hayır): ").strip().lower()

    if confirm in ("evet", "e", "yes", "y"):
        pipeline = RAGPipeline()
        pipeline.clear_all()
        console.print("[green]✓ Tüm veriler silindi. Veritabanı sıfırlandı.[/green]")
    else:
        console.print("[yellow]İptal edildi.[/yellow]")


# ── Ana Giriş Noktası ─────────────────────────────────────

def main():
    print_banner()

    # argparse ile alt-komut sistemi kur
    parser = argparse.ArgumentParser(
        prog="main.py",
        description="RAG Tabanlı NLP Belge Sorgulama Aracı",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""\
Örnekler:
  python main.py index  --path docs/rapor.pdf
  python main.py index  --path belgeler/
  python main.py query  "Projenin bütçesi nedir?"
  python main.py query  "Metodoloji nedir?" --k 8 -v
  python main.py search "derin öğrenme" --k 5
  python main.py info
  python main.py clear
""",
    )

    subparsers = parser.add_subparsers(dest="command", required=True, metavar="KOMUT")

    # ── index ──
    p_index = subparsers.add_parser(
        "index", help="Belge(ler)i ChromaDB'ye indexle"
    )
    p_index.add_argument(
        "--path", required=True,
        help="İndexlenecek dosya veya dizin yolu"
    )
    p_index.set_defaults(func=cmd_index)

    # ── query ──
    p_query = subparsers.add_parser(
        "query", help="Soru sor — LLM ile Türkçe yanıt al"
    )
    p_query.add_argument("question", help="Sorulacak soru metni")
    p_query.add_argument(
        "--k", type=int, default=5,
        help="Bağlam için kullanılacak chunk sayısı (varsayılan: 5)"
    )
    p_query.add_argument(
        "-v", "--verbose", action="store_true",
        help="Kullanılan ham metin parçalarını da göster"
    )
    p_query.set_defaults(func=cmd_query)

    # ── search ──
    p_search = subparsers.add_parser(
        "search", help="Semantik arama yap — LLM kullanmaz, hızlıdır"
    )
    p_search.add_argument("query", help="Aranacak metin veya anahtar kelime")
    p_search.add_argument(
        "--k", type=int, default=5,
        help="Gösterilecek sonuç sayısı (varsayılan: 5)"
    )
    p_search.set_defaults(func=cmd_search)

    # ── info ──
    p_info = subparsers.add_parser(
        "info", help="Veritabanı durumunu göster"
    )
    p_info.set_defaults(func=cmd_info)

    # ── clear ──
    p_clear = subparsers.add_parser(
        "clear", help="Tüm indexlenmiş verileri sil"
    )
    p_clear.set_defaults(func=cmd_clear)

    # Komutu ayrıştır ve ilgili fonksiyonu çağır
    args = parser.parse_args()
    args.func(args)


if __name__ == "__main__":
    main()
