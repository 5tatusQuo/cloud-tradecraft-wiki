from __future__ import annotations

from pathlib import Path

import typer

from tradewiki.compile import compile_page, compile_pages
from tradewiki.discovery.review import promote_candidate
from tradewiki.discovery.runner import discover_with_tavily
from tradewiki.ingest import ingest_registry
from tradewiki.indexing import write_indexes
from tradewiki.io import read_yaml
from tradewiki.llm import provider_from_config
from tradewiki.staleness import write_staleness_report
from tradewiki.validate import validate_wiki

app = typer.Typer(help="Maintain a sourced cloud tradecraft wiki.")


def compile_provider(config_path: Path):
    config = read_yaml(config_path)
    return provider_from_config(config.get("compile") or {})


@app.command()
def discover(
    config: Path = Path("config/discovery.yaml"),
    local_config: Path = Path("config/discovery.local.yaml"),
    candidates: Path = Path("sources/candidates.yaml"),
    registry: Path = Path("sources/registry.yaml"),
) -> None:
    found = discover_with_tavily(
        config_path=config,
        local_config_path=local_config,
        candidates_path=candidates,
        registry_path=registry,
    )
    typer.echo(f"Discovered {len(found)} new candidate source(s).")


@app.command()
def promote(
    candidate_id: str,
    candidates: Path = Path("sources/candidates.yaml"),
    registry: Path = Path("sources/registry.yaml"),
    trust_tier: str = "secondary",
) -> None:
    source = promote_candidate(
        candidate_id,
        candidates_path=candidates,
        registry_path=registry,
        trust_tier=trust_tier,
    )
    typer.echo(f"Promoted {candidate_id} to {source['id']}.")


@app.command()
def ingest(
    registry: Path = Path("sources/registry.yaml"),
    output: Path = Path("data/normalized"),
) -> None:
    revisions = ingest_registry(registry_path=registry, output_root=output)
    typer.echo(f"Ingested {len(revisions)} source revision(s).")


@app.command("index")
def index_command(
    registry: Path = Path("sources/registry.yaml"),
    wiki: Path = Path("wiki"),
    output: Path = Path("data/index"),
) -> None:
    write_indexes(registry_path=registry, wiki_dir=wiki, index_dir=output)
    typer.echo(f"Wrote indexes to {output}.")


@app.command()
def stale(
    registry: Path = Path("sources/registry.yaml"),
    wiki: Path = Path("wiki"),
    candidates: Path = Path("sources/candidates.yaml"),
    output: Path = Path("data/index/staleness.yaml"),
) -> None:
    report = write_staleness_report(
        registry_path=registry,
        wiki_dir=wiki,
        candidates_path=candidates,
        output_path=output,
    )
    stale_count = len(report.get("stale") or {})
    possible_count = len(report.get("possibly_stale") or {})
    typer.echo(f"Wrote stale report: {stale_count} stale, {possible_count} possibly stale.")


@app.command()
def refresh(
    config: Path = Path("config/wiki.yaml"),
    registry: Path = Path("sources/registry.yaml"),
    wiki: Path = Path("wiki"),
    candidates: Path = Path("sources/candidates.yaml"),
    normalized: Path = Path("data/normalized"),
    index_dir: Path = Path("data/index"),
    prompt: Path = Path("prompts/synthesize_page.md"),
    quality_prompt: Path = Path("prompts/quality_review.md"),
    strict: bool = True,
) -> None:
    revisions = ingest_registry(registry_path=registry, output_root=normalized)
    write_indexes(registry_path=registry, wiki_dir=wiki, index_dir=index_dir)
    report = write_staleness_report(
        registry_path=registry,
        wiki_dir=wiki,
        candidates_path=candidates,
        output_path=index_dir / "staleness.yaml",
    )
    compiled = compile_pages(
        wiki_dir=wiki,
        registry_path=registry,
        prompt_path=prompt,
        quality_prompt_path=quality_prompt,
        provider=compile_provider(config),
        quality_review=True,
    )
    result = validate_wiki(wiki_dir=wiki, registry_path=registry, strict=strict)
    if not result.ok:
        for error in result.errors:
            typer.echo(f"error: {error}", err=True)
        raise typer.Exit(code=1)
    typer.echo(
        "Refresh complete: "
        f"{len(revisions)} revision(s) ingested, "
        f"{len(compiled)} page(s) compiled, "
        f"{len(report.get('possibly_stale') or {})} page(s) possibly stale."
    )


@app.command("compile")
def compile_command(
    page: Path,
    config: Path = Path("config/wiki.yaml"),
    registry: Path = Path("sources/registry.yaml"),
    prompt: Path = Path("prompts/synthesize_page.md"),
    quality_prompt: Path = Path("prompts/quality_review.md"),
    quality_review: bool = True,
) -> None:
    compile_page(
        page_path=page,
        registry_path=registry,
        prompt_path=prompt,
        quality_prompt_path=quality_prompt,
        provider=compile_provider(config),
        quality_review=quality_review,
    )
    typer.echo(f"Compiled {page}.")


@app.command("compile-all")
def compile_all_command(
    config: Path = Path("config/wiki.yaml"),
    wiki: Path = Path("wiki"),
    registry: Path = Path("sources/registry.yaml"),
    prompt: Path = Path("prompts/synthesize_page.md"),
    quality_prompt: Path = Path("prompts/quality_review.md"),
    quality_review: bool = True,
) -> None:
    compiled = compile_pages(
        wiki_dir=wiki,
        registry_path=registry,
        prompt_path=prompt,
        quality_prompt_path=quality_prompt,
        provider=compile_provider(config),
        quality_review=quality_review,
    )
    typer.echo(f"Compiled {len(compiled)} wiki page(s).")


@app.command()
def validate(
    wiki: Path = Path("wiki"),
    registry: Path = Path("sources/registry.yaml"),
    strict: bool = False,
) -> None:
    result = validate_wiki(wiki_dir=wiki, registry_path=registry, strict=strict)
    for warning in result.warnings:
        typer.echo(f"warning: {warning}")
    if not result.ok:
        for error in result.errors:
            typer.echo(f"error: {error}", err=True)
        raise typer.Exit(code=1)
    typer.echo("Wiki validation passed.")


if __name__ == "__main__":
    app()
