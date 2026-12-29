#!/usr/bin/env python3
"""Standalone fail-closed validator for `.astra` v1.0 packages.

Zero third-party dependencies required so it runs cleanly in CI, local git hooks,
and the community backend alike.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import math
from pathlib import Path
import re
import sys
from typing import Any, Mapping

PACKAGE_FORMAT = "astra-package"
PACKAGE_SPEC_VERSION = "1.0"
MAX_PACKAGE_BYTES = 262_144

ALLOWED_KINDS = frozenset({"strategy", "prompt", "factor", "factor_set", "council"})
ALLOWED_VENUES = frozenset({"okx", "gate", "binance"})
ALLOWED_FEATURES = frozenset({
    "close_4h",
    "atr_4h_pct",
    "rsi_4h",
    "ema21_4h",
    "ema55_4h",
    "ret_3d_pct",
    "ret_14d_pct",
    "donchian_high_60_4h",
    "donchian_low_60_4h",
    "btc_ret_14d_pct",
    "adx_4h",
    "bb_width_4h_pct",
    "vol_ratio_4h",
    "ema_spread_4h_pct",
})
ALLOWED_PLAYBOOKS = frozenset({
    "S4_DONCHIAN_BREAKOUT",
    "S5_TREND_PULLBACK",
    "CUSTOM_4H_RULES",
    "shock_confirm_fade",
    "shock_continuation",
    "wide_range_repricing",
    "trend_reclaim_15m",
})
ALLOWED_OPS = frozenset({">", ">=", "<", "<="})
ALLOWED_MODES = frozenset({"candidate_portfolio_v3", "quant_pure", "llm_portfolio_v2"})

_SLUG_RE = re.compile(r"^[a-z0-9][a-z0-9._/-]{1,95}$")
_SEMVER_RE = re.compile(r"^\d+\.\d+\.\d+(?:-[0-9A-Za-z.-]+)?$")
_SHA256_RE = re.compile(r"^[a-f0-9]{64}$")

_FORBIDDEN_KEY_SUBSTRINGS = (
    "api_key",
    "apikey",
    "secret",
    "passphrase",
    "password",
    "credential",
    "private_key",
    "webhook",
    "model_binding",
    "risk_snapshot",
    "account_scope",
)
_SECRET_VALUE_PATTERNS = (
    ("api_key_prefix", re.compile(r"\b(?:sk-[A-Za-z0-9_-]{20,}|sk-ant-[A-Za-z0-9_-]{20,}|ghp_[A-Za-z0-9]{20,}|gho_[A-Za-z0-9]{20,}|AIza[0-9A-Za-z_-]{20,})\b")),
    ("bearer_token", re.compile(r"\bBearer\s+[A-Za-z0-9._\-]{16,}\b", re.IGNORECASE)),
    ("private_key_block", re.compile(r"-----BEGIN\s+[A-Z ]*PRIVATE KEY-----")),
    ("aws_access_key", re.compile(r"\bAKIA[0-9A-Z]{16}\b")),
)


def canonical_package_body(pkg: Mapping[str, Any]) -> dict[str, Any]:
    return {
        key: pkg[key]
        for key in ("format", "spec_version", "kind", "package_id", "version", "metadata", "compatibility", "payload")
        if key in pkg
    }


def compute_canonical_sha256(pkg: Mapping[str, Any]) -> str:
    body = canonical_package_body(pkg)
    encoded = json.dumps(body, sort_keys=True, ensure_ascii=False, separators=(",", ":"), allow_nan=False)
    return hashlib.sha256(encoded.encode("utf-8")).hexdigest()


def scan_for_secrets(obj: Any, *, path: str = "$") -> list[str]:
    findings: list[str] = []
    if isinstance(obj, Mapping):
        for key, value in obj.items():
            k_str = str(key)
            child = f"{path}.{k_str}"
            if any(sub in k_str.lower() for sub in _FORBIDDEN_KEY_SUBSTRINGS):
                findings.append(f"Forbidden sensitive key at {child}")
                continue
            findings.extend(scan_for_secrets(value, path=child))
    elif isinstance(obj, list):
        for idx, item in enumerate(obj):
            findings.extend(scan_for_secrets(item, path=f"{path}[{idx}]"))
    elif isinstance(obj, str):
        for label, pat in _SECRET_VALUE_PATTERNS:
            if pat.search(obj):
                findings.append(f"Potential secret ({label}) at {path}")
    return findings


def _validate_conditions(conditions: Any, label: str, errors: list[str]) -> None:
    if not isinstance(conditions, list) or len(conditions) > 12:
        errors.append(f"{label} must be a list of at most 12 conditions")
        return
    for idx, cond in enumerate(conditions):
        if not isinstance(cond, dict):
            errors.append(f"{label}[{idx}] must be an object")
            continue
        feat = cond.get("feature")
        op = cond.get("op")
        val = cond.get("value")
        if feat not in ALLOWED_FEATURES:
            errors.append(f"{label}[{idx}].feature unsupported: {feat!r}")
        if op not in ALLOWED_OPS:
            errors.append(f"{label}[{idx}].op unsupported: {op!r}")
        if isinstance(val, str):
            if val not in ALLOWED_FEATURES:
                errors.append(f"{label}[{idx}].value feature unsupported: {val!r}")
        elif isinstance(val, (int, float)) and not isinstance(val, bool):
            if not math.isfinite(float(val)):
                errors.append(f"{label}[{idx}].value must be finite")
        else:
            errors.append(f"{label}[{idx}].value must be a feature name or number")


def _validate_rules(rules: Any, errors: list[str]) -> None:
    if not isinstance(rules, dict):
        errors.append("payload.rules must be an object")
        return
    long_c = rules.get("long", [])
    short_c = rules.get("short", [])
    _validate_conditions(long_c, "payload.rules.long", errors)
    _validate_conditions(short_c, "payload.rules.short", errors)
    if not long_c and not short_c:
        errors.append("payload.rules requires at least one long or short condition")
    stop_atr = rules.get("stop_atr", 2.5)
    trail_atr = rules.get("trail_atr", 3.0)
    if not (isinstance(stop_atr, (int, float)) and not isinstance(stop_atr, bool) and 1 <= float(stop_atr) <= 5):
        errors.append("payload.rules.stop_atr must be in [1, 5]")
    if not (isinstance(trail_atr, (int, float)) and not isinstance(trail_atr, bool) and 1 <= float(trail_atr) <= 6):
        errors.append("payload.rules.trail_atr must be in [1, 6]")


def validate_package_dict(pkg: Any, *, require_sha: bool = True) -> list[str]:
    """Validate an `.astra` v1.0 dict; return list of error strings (empty = valid)."""
    errors: list[str] = []
    if not isinstance(pkg, dict):
        return ["Top-level JSON must be an object"]

    raw_bytes = len(json.dumps(pkg, ensure_ascii=False, allow_nan=False).encode("utf-8"))
    if raw_bytes > MAX_PACKAGE_BYTES:
        errors.append(f"Package size {raw_bytes} exceeds max {MAX_PACKAGE_BYTES} bytes")

    errors.extend(scan_for_secrets(pkg))

    if pkg.get("format") != PACKAGE_FORMAT:
        errors.append(f"format must be {PACKAGE_FORMAT!r}")
    if pkg.get("spec_version") != PACKAGE_SPEC_VERSION:
        errors.append(f"spec_version must be {PACKAGE_SPEC_VERSION!r}")

    kind = pkg.get("kind")
    if kind not in ALLOWED_KINDS:
        errors.append(f"Unsupported kind: {kind!r}")

    pkg_id = str(pkg.get("package_id") or "")
    if not _SLUG_RE.match(pkg_id):
        errors.append(f"Invalid package_id: {pkg_id!r}")

    ver = str(pkg.get("version") or "")
    if not _SEMVER_RE.match(ver):
        errors.append(f"Invalid semver version: {ver!r}")

    meta = pkg.get("metadata")
    if not isinstance(meta, dict) or not str(meta.get("name") or "").strip():
        errors.append("metadata.name is required")

    compat = pkg.get("compatibility")
    if not isinstance(compat, dict):
        errors.append("compatibility object is required")
    else:
        venues = compat.get("venues") or []
        if not isinstance(venues, list) or not venues or any(v not in ALLOWED_VENUES for v in venues):
            errors.append(f"compatibility.venues must be a non-empty subset of {sorted(ALLOWED_VENUES)}")
        for feat in compat.get("required_features") or []:
            if feat not in ALLOWED_FEATURES:
                errors.append(f"compatibility.required_features contains unsupported feature {feat!r}")
        for pb in compat.get("required_playbooks") or []:
            if pb not in ALLOWED_PLAYBOOKS:
                errors.append(f"compatibility.required_playbooks contains unknown playbook {pb!r}")

    payload = pkg.get("payload")
    if not isinstance(payload, dict):
        errors.append("payload must be an object")
    elif kind == "strategy":
        mode = payload.get("mode")
        if mode not in ALLOWED_MODES:
            errors.append(f"strategy payload.mode unsupported: {mode!r}")
        if mode == "llm_portfolio_v2" and payload.get("rules") is not None:
            errors.append("llm_portfolio_v2 cannot specify rules")
        if mode == "quant_pure" and (payload.get("embedded_prompt") or payload.get("prompt_instruction")):
            errors.append("quant_pure cannot specify prompt fields")
        if payload.get("rules") is not None:
            _validate_rules(payload["rules"], errors)
        for pb in (payload.get("playbook_overrides") or {}).keys():
            if pb not in ALLOWED_PLAYBOOKS:
                errors.append(f"Unknown playbook override: {pb!r}")
    elif kind == "factor":
        if not payload.get("conditions"):
            errors.append("factor payload.conditions must be non-empty")
        else:
            _validate_conditions(payload.get("conditions"), "payload.conditions", errors)
    elif kind == "factor_set":
        _validate_rules(payload.get("rules"), errors)
    elif kind == "prompt":
        if not str(payload.get("name") or "").strip():
            errors.append("prompt payload.name is required")

    if isinstance(payload, dict) and (kind == "council" or (kind == "strategy" and payload.get("embedded_council") is not None)):
        council = payload if kind == "council" else payload["embedded_council"]
        roles = council.get("roles") if isinstance(council, dict) else None
        if not isinstance(roles, dict) or not roles:
            errors.append("council payload.roles must be a non-empty object")
        else:
            for rid, role in roles.items():
                if not isinstance(role, dict) or not str(role.get("prompt") or "").strip():
                    errors.append(f"council role {rid!r} missing prompt")
                elif role.get("model_id"):
                    errors.append(f"council role {rid!r} must clear model_id before publishing")

    integrity = pkg.get("integrity")
    declared_sha = str((integrity or {}).get("canonical_sha256") or "") if isinstance(integrity, dict) else ""
    if declared_sha:
        if not _SHA256_RE.match(declared_sha):
            errors.append("integrity.canonical_sha256 has invalid format")
        else:
            computed = compute_canonical_sha256(pkg)
            if declared_sha != computed:
                errors.append(f"integrity.canonical_sha256 mismatch (declared {declared_sha[:12]} != computed {computed[:12]})")
    elif require_sha:
        errors.append("integrity.canonical_sha256 is required for published packages")

    return errors


def validate_file(path: Path, *, require_sha: bool = True) -> list[str]:
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except Exception as exc:
        return [f"JSON parse error: {exc}"]
    return validate_package_dict(data, require_sha=require_sha)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Validate .astra v1.0 package file(s).")
    parser.add_argument("targets", nargs="+", help="File(s) or directory(ies) containing .astra packages")
    parser.add_argument("--allow-missing-sha", action="store_true", help="Allow omitted canonical_sha256")
    args = parser.parse_args(argv)

    files: list[Path] = []
    for raw in args.targets:
        p = Path(raw)
        if p.is_dir():
            files.extend(sorted(p.rglob("*.astra")))
        elif p.is_file():
            files.append(p)
        else:
            print(f"ERROR: target not found: {raw}", file=sys.stderr)
            return 2

    if not files:
        print("ERROR: no .astra files found", file=sys.stderr)
        return 2

    failures = 0
    for fpath in files:
        errs = validate_file(fpath, require_sha=not args.allow_missing_sha)
        if errs:
            failures += 1
            print(f"FAIL {fpath}:")
            for err in errs:
                print(f"  - {err}")

    if failures:
        print(f"\nValidation failed: {failures}/{len(files)} file(s) invalid.", file=sys.stderr)
        return 1
    print(f"OK: validated {len(files)} .astra package(s) with 0 errors.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
