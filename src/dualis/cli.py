"""Command-line entry point for DUALIS RAG (Typer).

Commands: ingest, reindex, stats, admin rollback. Search/ask/eval are added in
later phases.
"""

from __future__ import annotations

import asyncio
from pathlib import Path

import typer

from dualis import __version__
from dualis.config.settings import get_settings
from dualis.contracts.common import Locale
from dualis.evaluation.dataset import load_questions
from dualis.evaluation.runner import EvalRunner, write_report
from dualis.graph import GraphLinker
from dualis.ingestion.manifest import load_manifest
from dualis.ingestion.pipeline import IngestionPipeline
from dualis.llm.embeddings import HashingEmbedder
from dualis.retrieval.analysis import QueryAnalyzer
from dualis.retrieval.rerank import MMRReranker
from dualis.retrieval.retriever import RetrievalPipeline
from dualis.storage.neo4j import Neo4jAdapter
from dualis.storage.postgres import (
    PostgresRepository,
    make_engine,
    make_sessionmaker,
)
from dualis.storage.qdrant import QdrantAdapter

app = typer.Typer(add_completion=False, help="DUALIS RAG CLI")
admin_app = typer.Typer(help="Admin operations")
app.add_typer(admin_app, name="admin")


def _version_callback(value: bool) -> None:
    if value:
        typer.echo(f"dualis {__version__}")
        raise typer.Exit


@app.callback()
def _main(
    version: bool = typer.Option(
        False, "--version", callback=_version_callback, is_eager=True, help="Show version and exit."
    ),
) -> None:
    """DUALIS RAG."""


def main() -> None:
    """Console entry point: invoke the Typer application."""
    app()


async def _ingest(manifest_path: Path, base_dir: Path, run_id: str | None) -> None:
    settings = get_settings()
    manifest = load_manifest(manifest_path)
    engine = make_engine(settings.database_url)
    sessionmaker = make_sessionmaker(engine)
    qdrant = QdrantAdapter(settings.qdrant_url)
    neo4j = Neo4jAdapter(settings.neo4j_uri, settings.neo4j_user, settings.neo4j_password)
    try:
        async with sessionmaker() as session:
            repo = PostgresRepository(session)
            pipeline = IngestionPipeline(repo, qdrant, neo4j, HashingEmbedder(), settings.tenant_id)
            report = await pipeline.ingest(manifest, base_dir, run_id=run_id)
            await session.commit()
        typer.echo(
            f"status={report.status} run={report.run_id} docs={report.documents} "
            f"chunks={report.chunks} facts={report.facts} entities={report.entities} "
            f"collection={report.collection}"
        )
        if report.errors:
            for err in report.errors:
                typer.echo(f"error: {err}")
            raise typer.Exit(code=1)
    finally:
        await qdrant.close()
        await neo4j.close()
        await engine.dispose()


@app.command()
def ingest(
    manifest: Path = typer.Option(..., "--manifest", help="Handbook manifest YAML"),
    base_dir: Path = typer.Option(..., "--base-dir", help="Directory with document files"),
    run_id: str | None = typer.Option(None, "--run-id", help="Reuse a run id for idempotency"),
) -> None:
    """Ingest a handbook manifest into Postgres, Qdrant and Neo4j."""
    asyncio.run(_ingest(manifest, base_dir, run_id))


@app.command()
def reindex(
    manifest: Path = typer.Option(..., "--manifest"),
    base_dir: Path = typer.Option(..., "--base-dir"),
) -> None:
    """Rebuild the index for a handbook from its manifest (new run)."""
    asyncio.run(_ingest(manifest, base_dir, None))


@app.command()
def search(
    query: str = typer.Option(..., "--query", help="Natural-language query"),
    locale: str = typer.Option("en", "--locale", help="Response locale (en/ru)"),
) -> None:
    """Search the active handbook indices and print ranked evidence."""
    settings = get_settings()
    engine = make_engine(settings.database_url)
    sessionmaker = make_sessionmaker(engine)
    qdrant = QdrantAdapter(settings.qdrant_url)
    embedder = HashingEmbedder()
    reranker = MMRReranker(embedder=embedder)
    neo4j = Neo4jAdapter(settings.neo4j_uri, settings.neo4j_user, settings.neo4j_password)

    async def _run() -> None:
        try:
            async with sessionmaker() as session:
                repo = PostgresRepository(session)
                graph_linker = GraphLinker(neo4j, repo, settings.tenant_id)
                pipeline = RetrievalPipeline(
                    repo, qdrant, embedder, reranker, settings.tenant_id, graph_linker=graph_linker
                )
                analysis = QueryAnalyzer().analyze(query, Locale(locale))
                result = await pipeline.retrieve(analysis)
                for ev in result.evidence:
                    typer.echo(
                        f"[{ev.handbook_id}:{ev.source}] {ev.doc_id} {'/'.join(ev.section_path)} "
                        f"score={ev.score:.3f} :: {ev.text[:120]}"
                    )
                typer.echo(
                    f"selected={len(result.context.items)} tokens={result.context.token_count} "
                    f"facts={result.trace.facts_used} degraded={result.trace.degraded}"
                )
        finally:
            await qdrant.close()
            await neo4j.close()
            await engine.dispose()

    asyncio.run(_run())


@app.command()
def eval(
    dataset: Path = typer.Option(Path("data/eval/questions.jsonl"), "--dataset"),
    out: Path | None = typer.Option(None, "--out", help="Write JSON report to this path"),
) -> None:
    """Run the retrieval eval dataset and print Recall/nDCG."""
    settings = get_settings()
    engine = make_engine(settings.database_url)
    sessionmaker = make_sessionmaker(engine)
    qdrant = QdrantAdapter(settings.qdrant_url)
    embedder = HashingEmbedder()
    neo4j = Neo4jAdapter(settings.neo4j_uri, settings.neo4j_user, settings.neo4j_password)

    async def _run() -> None:
        try:
            async with sessionmaker() as session:
                repo = PostgresRepository(session)
                graph_linker = GraphLinker(neo4j, repo, settings.tenant_id)
                pipeline = RetrievalPipeline(
                    repo,
                    qdrant,
                    embedder,
                    MMRReranker(embedder=embedder),
                    settings.tenant_id,
                    graph_linker=graph_linker,
                )
                runner = EvalRunner(pipeline, QueryAnalyzer())
                report = await runner.run(load_questions(dataset))
                typer.echo(
                    f"total={report.total} recall@20={report.recall_at_20:.3f} "
                    f"recall@5={report.recall_at_5:.3f} precision@5={report.precision_at_5:.3f} "
                    f"ndcg@10={report.ndcg_at_10:.3f} mrr={report.mrr:.3f} "
                    f"degraded={report.degraded}"
                )
                if out is not None:
                    write_report(report, out)
                    typer.echo(f"report={out}")
        finally:
            await qdrant.close()
            await neo4j.close()
            await engine.dispose()

    asyncio.run(_run())


@app.command()
def stats(handbook: str | None = typer.Option(None, "--handbook")) -> None:
    """Show chunk counts per handbook."""
    settings = get_settings()
    engine = make_engine(settings.database_url)
    sessionmaker = make_sessionmaker(engine)

    async def _run() -> None:
        try:
            async with sessionmaker() as session:
                repo = PostgresRepository(session)
                total = await repo.count_chunks(settings.tenant_id)
                typer.echo(f"tenant={settings.tenant_id} total_chunks={total}")
                if handbook:
                    count = await repo.count_chunks(settings.tenant_id, handbook)
                    typer.echo(f"handbook={handbook} chunks={count}")
        finally:
            await engine.dispose()

    asyncio.run(_run())


@admin_app.command("rollback")
def admin_rollback(
    handbook: str = typer.Option(..., "--handbook"), to_run: str = typer.Option(..., "--to-run")
) -> None:
    """Roll back a handbook to a previous run (deactivates the given run's graph nodes)."""
    settings = get_settings()
    neo4j = Neo4jAdapter(settings.neo4j_uri, settings.neo4j_user, settings.neo4j_password)

    async def _run() -> None:
        try:
            await neo4j.rollback_run(settings.tenant_id, to_run)
            typer.echo(f"rolled_back handbook={handbook} run={to_run}")
        finally:
            await neo4j.close()

    asyncio.run(_run())


if __name__ == "__main__":
    app()
