#!/usr/bin/env python3
"""Build the Product Fieldnotes static site from JSON editions."""
from __future__ import annotations

import argparse
import json
from pathlib import Path
from jinja2 import Environment, FileSystemLoader, select_autoescape

try:
    from scripts.editorial_gates import (
        assert_no_private_leak,
        recent_rotation_values,
        validate_weekly_report,
        validate_learning_report,
    )
except ModuleNotFoundError:  # Direct execution: python scripts/build.py
    from editorial_gates import (
        assert_no_private_leak,
        recent_rotation_values,
        validate_weekly_report,
        validate_learning_report,
    )

ROOT = Path(__file__).resolve().parents[1]
CONTENT = ROOT / "content"
TEMPLATES = ROOT / "templates"
REPORTS = ROOT / "reports"
PRIVATE_PROFILE = ROOT / "private" / "ellie-profile.json"

def load_reports(content_dir: Path | None = None) -> list[dict]:
    content_dir = content_dir or CONTENT
    reports = []
    for path in sorted(content_dir.glob("*.json"), reverse=True):
        with path.open(encoding="utf-8") as handle:
            report = json.load(handle)
        required = {"slug", "date", "title", "dek", "developments", "sources"}
        if report.get("edition_type") in ("learning_edition", "magazine"):
            required.discard("developments")
        missing = required - report.keys()
        if missing:
            raise ValueError(f"{path.name} missing: {', '.join(sorted(missing))}")
        if report.get('edition_type') == 'magazine':
            validate_magazine(report, path.stem)
        source_ids = {int(item["id"]) for item in report["sources"]}
        used_ids: set[int] = set()
        for item in report.get("developments", []):
            used_ids.update(map(int, item.get("source_ids", [])))
        for section in ("technique", "book", "foundation"):
            used_ids.update(map(int, (report.get(section) or {}).get("source_ids", [])))
        if not used_ids.issubset(source_ids):
            raise ValueError(f"{path.name} cites missing sources: {sorted(used_ids - source_ids)}")
        if report.get("edition_type") == "learning_edition":
            validate_learning_report(report)
        if report.get("edition_type") == "weekly_dossier":
            recent = recent_rotation_values(content_dir, limit=30, exclude_slug=report.get("slug"))
            validate_weekly_report(report, recent=recent)
        reports.append(report)
    if not reports:
        raise ValueError("No report JSON files found")
    return reports

def validate_magazine(report, stem):
    import re
    from datetime import date
    from urllib.parse import urlsplit

    def text(value):
        if not isinstance(value, str) or not value.strip():
            raise ValueError('Expected nonempty editorial text')
        return value

    if report.get('schema_version') != 3 or report['slug'] != stem or not re.fullmatch(r'\d{4}-\d{2}-\d{2}-fieldnotes', stem):
        raise ValueError('Invalid magazine version or slug')
    if date.fromisoformat(stem[:10]).strftime('%B %d, %Y').replace(' 0', ' ') != report['date']:
        raise ValueError('Magazine date mismatch')
    for key in ('title', 'dek', 'reading_time'):
        text(report.get(key))
    if not isinstance(report.get('topics'), list) or not report['topics']:
        raise ValueError('Missing topics')
    for topic in report['topics']:
        text(topic)
    for n, source in enumerate(report['sources'], 1):
        text(source.get('title'))
        url = urlsplit(text(source.get('url')))
        if source.get('id') != n or url.scheme != 'https' or not url.hostname:
            raise ValueError('Bad magazine source')
    stories = report.get('stories')
    if not stories or stories[0].get('kind') != 'Field case':
        raise ValueError('Lead with a field case')
    used = set()
    for story in stories:
        text(story.get('title'))
        kind = text(story.get('kind'))
        if kind == 'Bookshelf' or 'access' in story:
            text(story.get('access'))
        paragraphs = story.get('paragraphs')
        if not isinstance(paragraphs, list) or not paragraphs:
            raise ValueError('Missing paragraphs')
        refs = set(re.findall(r'\[([0-9]+)\]', ' '.join(map(text, paragraphs))))
        if not refs and kind != 'Leadership':
            raise ValueError('Missing story citation')
        used.update(refs)
        if 'comparison' in story:
            table = story['comparison']
            if not isinstance(table, dict):
                raise ValueError('Invalid comparison')
            text(table.get('caption'))
            headers, rows = table.get('headers'), table.get('rows')
            if not isinstance(headers, list) or len(headers) < 3 or not isinstance(rows, list) or not rows:
                raise ValueError('Missing comparison choices or rows')
            for row in [headers, *rows]:
                if not isinstance(row, list) or len(row) != len(headers):
                    raise ValueError('Incomplete comparison row')
                for cell in row:
                    text(cell)
        if 'panel' in story:
            text(story['panel'].get('title'))
            lines = story['panel'].get('lines')
            if not isinstance(lines, list) or not lines:
                raise ValueError('Missing panel copy')
            for line in lines:
                text(line)
    if used != {str(s['id']) for s in report['sources']}:
        raise ValueError('Unmatched source references')


def build() -> None:
    env = Environment(loader=FileSystemLoader(TEMPLATES), autoescape=select_autoescape(["html", "xml"]), trim_blocks=True, lstrip_blocks=True)
    def render(report, base):
        name = 'magazine.html' if report.get('edition_type') == 'magazine' else 'report.html'
        return env.get_template(name).render(report=report, base=base)
    archive_template = env.get_template("archive.html")
    reports = load_reports()
    REPORTS.mkdir(parents=True, exist_ok=True)

    for report in reports:
        output = render(report, '../')
        (REPORTS / f"{report['slug']}.html").write_text(output, encoding="utf-8")

    latest = reports[0]
    (ROOT / "index.html").write_text(render(latest, ''), encoding="utf-8")
    (ROOT / "archive.html").write_text(archive_template.render(reports=reports), encoding="utf-8")
    (ROOT / "reports.json").write_text(json.dumps([
        {key: report[key] for key in ("slug", "date", "title", "dek", "reading_time", "topics")}
        for report in reports
    ], indent=2), encoding="utf-8")
    if PRIVATE_PROFILE.exists():
        with PRIVATE_PROFILE.open(encoding="utf-8") as handle:
            assert_no_private_leak(ROOT, json.load(handle))
    print(f"Built {len(reports)} edition(s); latest={latest['slug']}")

if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.parse_args()
    build()
