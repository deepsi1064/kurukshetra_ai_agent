
import sys
from pathlib import Path

ROOT = Path(__file__).parent.parent
sys.path.insert(0, str(ROOT))

from rich.console import Console
from rich.panel   import Panel

console = Console()


def main():
    console.print(Panel("[bold gold]KURUKSHETRA — Setup[/bold gold]", border_style="gold3"))

    # 1. Config check
    from config import validate_config, GROQ_MODEL
    ok, err = validate_config()
    if not ok:
        console.print(f"[red]✗ Config error:[/red]\n{err}")
        return
    console.print(f"[green]✓ Groq API key found. Model: {GROQ_MODEL}[/green]")

    # 2. Dirs
    from config import CHROMA_DIR
    CHROMA_DIR.mkdir(parents=True, exist_ok=True)
    console.print("[green]✓ Data directories ready[/green]")

    # 3. Corpus check
    from config import CORPUS
    if not CORPUS.exists():
        console.print(f"[red]✗ Corpus missing at {CORPUS}[/red]")
        return
    console.print(f"[green]✓ Corpus found ({CORPUS.stat().st_size // 1024}KB)[/green]")

    # 4. Ingest into ChromaDB
    console.print("\nEmbedding corpus into ChromaDB (CPU, ~20s first time)...")
    console.print("[dim]Downloads ~80MB embedding model on first run (one time only)[/dim]")
    from rag.retriever import get_rag
    rag = get_rag()
    n   = rag.ingest(force=False)
    console.print(f"[green]✓ {n} chunks stored in ChromaDB[/green]")

    # 5. Test retrieval
    test = rag.retrieve("Karna loyalty Duryodhana armor")
    if test:
        console.print(f"[green]✓ RAG retrieval working[/green]")
        console.print(f"[dim]Sample: {test[:100]}...[/dim]")
    else:
        console.print("[yellow]⚠ RAG retrieval returned empty. Check corpus file.[/yellow]")

    # 6. Test Groq directly (no langchain-groq)
    console.print("\nTesting Groq API connection...")
    try:
        import groq as groq_sdk
        from config import GROQ_API_KEY, GROQ_MODEL
        client = groq_sdk.Groq(api_key=GROQ_API_KEY)
        resp   = client.chat.completions.create(
            model=GROQ_MODEL,
            messages=[{"role": "user", "content": "Say only: Jai Shri Krishna"}],
            max_tokens=20,
        )
        answer = resp.choices[0].message.content
        console.print(f"[green]✓ Groq API working → {answer.strip()}[/green]")
    except Exception as e:
        console.print(f"[red]✗ Groq API error: {e}[/red]")
        console.print("[yellow]Check your GROQ_API_KEY in .env[/yellow]")
        return

    console.print(Panel(
        "[bold green]✓ All checks passed![/bold green]\n\n"
        "Launch the app:\n"
        "[bold cyan]streamlit run ui/app.py[/bold cyan]",
        border_style="green",
    ))


if __name__ == "__main__":
    main()
