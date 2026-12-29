# AstraQuant Strategies & `.astra` v1.0 Protocol

<a href="https://github.com/0xethanq"><img src="https://raw.githubusercontent.com/0xethanq/0xethanq/main/assets/fay.png" width="36" height="36" align="absmiddle" alt="" /> Maintained by 小菲鹅 FAY</a>

Official open specification, JSON Schema, static security validator, and curated seed catalog for **AstraQuant Strategy Hub** (`community.astraquant.top`).

Works seamlessly across all three AstraQuant single-venue editions:
- **OKX Edition** (`astra-quant-agent`)
- **Gate Edition** (`astra-quant-gate`)
- **Binance Edition** (`astra-quant-binance`)

## Repository Layout

- `schemas/astra-package.v1.schema.json` — Canonical JSON Schema (Draft 2020-12) for `.astra` v1.0 declarative packages (`strategy`, `prompt`, `factor`, `factor_set`, `council`).
- `tools/validate_package.py` — Standalone static validator (schema compliance, canonical SHA-256 integrity, fail-closed secret scanner, closed-bar feature & playbook whitelist).
- `tools/build_catalog_index.py` — Generates `catalog/index.json` for community sync and offline inspection.
- `official/` — Curated, compatibility-verified official seed assets:
  - `official/strategies/` (10 complete strategy suites)
  - `official/prompts/` (20 AI trading & veto prompt templates)
  - `official/factors/` (10 closed-bar 4H factor blocks)
  - `official/factor_sets/` (12 reusable 4H factor rule sets)
  - `official/councils/` (3 multi-seat committee profiles with stripped model IDs)
- `docs/guides/` (15 deployment, risk, replay, and operations guides)
- `docs/research/` (5 quantitative regime & factor research notes)

## Security & Safety Guarantees

1. **Declarative JSON Only**: Zero executable Python/JS/Shell code.
2. **Zero Credential Leakage**: Any secret key/token pattern or private binding (`api_key`, `model_binding`, `risk_snapshot`, `sk-...`, `Bearer ...`) fails validation immediately.
3. **Never Auto-Activates Live Trading**: AstraQuant imports every `.astra` package as an inactive candidate and clamps advisory risk overrides against the operator's local caps.

## Local Validation

```bash
python3 tools/validate_package.py official/
python3 tools/build_catalog_index.py --check
python3 -m unittest tools/test_validator.py
```

## Licensing

- **Protocol Schema & Tooling** (`schemas/`, `tools/`, `.github/`): **MIT License** (`LICENSE-MIT`).
- **Strategy, Prompt, Factor & Research Content** (`official/`, `docs/`): **CC-BY-4.0** (`LICENSE-CC-BY-4.0`).

> **Risk Disclaimer**: Perpetual futures trading involves substantial risk of loss. All strategies, factors, and prompts in this repository are provided for educational and research purposes only and do not constitute financial advice.
