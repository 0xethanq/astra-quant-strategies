#!/usr/bin/env python3
"""Build or verify `catalog/index.json` from validated official `.astra` packages and docs."""
from __future__ import annotations

import argparse
import json
from pathlib import Path
import sys

from validate_package import validate_file

REPO_ROOT = Path(__file__).resolve().parents[1]
OFFICIAL_DIR = REPO_ROOT / "official"
DOCS_DIR = REPO_ROOT / "docs"
INDEX_FILE = REPO_ROOT / "catalog" / "index.json"


def build_index() -> dict:
    packages = []
    for path in sorted(OFFICIAL_DIR.rglob("*.astra")):
        errs = validate_file(path, require_sha=True)
        if errs:
            raise ValueError(f"Invalid package {path}: {'; '.join(errs)}")
        data = json.loads(path.read_text(encoding="utf-8"))
        meta = data["metadata"]
        compat = data["compatibility"]
        packages.append({
            "package_id": data["package_id"],
            "kind": data["kind"],
            "version": data["version"],
            "path": path.relative_to(REPO_ROOT).as_posix(),
            "name": meta["name"],
            "summary": meta.get("summary", ""),
            "author": meta.get("author", {}),
            "style": meta.get("style", "custom"),
            "timeframe": meta.get("timeframe", "4h"),
            "risk_tier": meta.get("risk_tier", "balanced"),
            "tags": meta.get("tags", []),
            "venues": compat.get("venues", []),
            "min_client_version": compat.get("min_client_version", "1.1.0"),
            "mode": data["payload"].get("mode") if data["kind"] == "strategy" else None,
            "veto_mode": data["payload"].get("veto_mode") if data["kind"] == "strategy" else None,
            "requires_llm": bool(compat.get("requires_llm", False)),
            "canonical_sha256": data["integrity"]["canonical_sha256"],
            "is_official": True,
        })

    docs = []
    if DOCS_DIR.exists():
        for doc_path in sorted(DOCS_DIR.rglob("*.md")):
            first_line = doc_path.read_text(encoding="utf-8").splitlines()[0].lstrip("# ").strip()
            category = doc_path.parent.name
            docs.append({
                "slug": doc_path.stem,
                "category": category,
                "title": first_line,
                "path": doc_path.relative_to(REPO_ROOT).as_posix(),
            })

    return {
        "schema_version": "1.0",
        "counts": {
            "total_packages": len(packages),
            "strategies": sum(1 for p in packages if p["kind"] == "strategy"),
            "prompts": sum(1 for p in packages if p["kind"] == "prompt"),
            "factors": sum(1 for p in packages if p["kind"] == "factor"),
            "factor_sets": sum(1 for p in packages if p["kind"] == "factor_set"),
            "councils": sum(1 for p in packages if p["kind"] == "council"),
            "docs": len(docs),
        },
        "packages": packages,
        "docs": docs,
    }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Build or check catalog/index.json")
    parser.add_argument("--check", action="store_true", help="Fail if catalog/index.json is out of sync")
    args = parser.parse_args(argv)

    index = build_index()
    rendered = json.dumps(index, ensure_ascii=False, indent=2) + "\n"
    if args.check:
        if not INDEX_FILE.is_file() or INDEX_FILE.read_text(encoding="utf-8") != rendered:
            print("ERROR: catalog/index.json is out of date. Run: python3 tools/build_catalog_index.py", file=sys.stderr)
            return 1
        print(f"OK: catalog/index.json matches ({index['counts']['total_packages']} packages, {index['counts']['docs']} docs).")
        return 0

    INDEX_FILE.parent.mkdir(parents=True, exist_ok=True)
    INDEX_FILE.write_text(rendered, encoding="utf-8")
    print(f"Wrote {INDEX_FILE} ({index['counts']}).")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
