"""Unit tests for the standalone `.astra` v1.0 validator."""
from __future__ import annotations

import copy
import unittest

from validate_package import (
    PACKAGE_FORMAT,
    compute_canonical_sha256,
    validate_package_dict,
)


def _valid_strategy() -> dict:
    pkg = {
        "format": PACKAGE_FORMAT,
        "spec_version": "1.0",
        "kind": "strategy",
        "package_id": "astra-official/test-quant-pure",
        "version": "1.0.0",
        "metadata": {
            "name": "Test Quant Pure",
            "summary": "Closed-bar 4H breakout",
            "author": {"handle": "astraquant-official", "display_name": "AstraQuant Team"},
            "style": "breakout",
            "timeframe": "4h",
            "risk_tier": "balanced",
            "tags": ["btc", "4h"],
        },
        "compatibility": {
            "min_client_version": "1.1.0",
            "venues": ["okx", "gate", "binance"],
            "required_features": ["close_4h", "donchian_high_60_4h"],
            "required_playbooks": ["CUSTOM_4H_RULES"],
            "requires_llm": False,
            "requires_council": False,
        },
        "payload": {
            "name": "Test Quant Pure",
            "mode": "quant_pure",
            "schema_version": "quant_pure",
            "cadence_minutes": 60,
            "exit_policy": "managed",
            "veto_mode": "deterministic",
            "rules": {
                "long": [{"feature": "close_4h", "op": ">", "value": "donchian_high_60_4h"}],
                "short": [],
                "stop_atr": 3.0,
                "trail_atr": 3.5,
            },
        },
    }
    pkg["integrity"] = {"canonical_sha256": compute_canonical_sha256(pkg)}
    return pkg


class ValidatePackageTest(unittest.TestCase):
    def test_valid_strategy_passes(self):
        self.assertEqual(validate_package_dict(_valid_strategy()), [])

    def test_secret_value_rejected(self):
        bad = _valid_strategy()
        bad["metadata"]["summary"] = "leaked sk-1234567890abcdefghijklmnop"
        bad["integrity"]["canonical_sha256"] = compute_canonical_sha256(bad)
        errs = validate_package_dict(bad)
        self.assertTrue(any("secret" in e.lower() for e in errs))

    def test_forbidden_key_rejected(self):
        bad = _valid_strategy()
        bad["api_key"] = "oops"
        errs = validate_package_dict(bad)
        self.assertTrue(any("sensitive key" in e.lower() for e in errs))

    def test_unknown_feature_rejected(self):
        bad = _valid_strategy()
        bad["payload"]["rules"]["long"][0]["feature"] = "magic_oracle_feature"
        bad["integrity"]["canonical_sha256"] = compute_canonical_sha256(bad)
        errs = validate_package_dict(bad)
        self.assertTrue(any("unsupported" in e.lower() for e in errs))

    def test_sha_mismatch_rejected(self):
        bad = copy.deepcopy(_valid_strategy())
        bad["integrity"]["canonical_sha256"] = "a" * 64
        errs = validate_package_dict(bad)
        self.assertTrue(any("mismatch" in e.lower() for e in errs))

    def test_quant_pure_with_prompt_rejected(self):
        bad = _valid_strategy()
        bad["payload"]["prompt_instruction"] = "Override pure quant"
        bad["integrity"]["canonical_sha256"] = compute_canonical_sha256(bad)
        errs = validate_package_dict(bad)
        self.assertTrue(any("quant_pure" in e for e in errs))

    def test_suite_must_strip_embedded_model_bindings(self):
        pkg = _valid_strategy()
        pkg["payload"].update(mode="candidate_portfolio_v3", schema_version="candidate_portfolio_v3",
                              embedded_council={"roles": {"cio": {"prompt": "Review.", "model_id": "private"}}})
        pkg["integrity"]["canonical_sha256"] = compute_canonical_sha256(pkg)
        self.assertTrue(any("model_id" in e for e in validate_package_dict(pkg)))

    def test_council_with_non_empty_model_id_rejected(self):
        council = {
            "format": PACKAGE_FORMAT,
            "spec_version": "1.0",
            "kind": "council",
            "package_id": "astra-official/bad-council",
            "version": "1.0.0",
            "metadata": {"name": "Bad Council", "summary": "Has model id"},
            "compatibility": {"min_client_version": "1.1.0", "venues": ["okx", "gate", "binance"]},
            "payload": {
                "enabled": True,
                "consensus_mode": "cio",
                "timeout_seconds": 60,
                "roles": {
                    "cio": {"prompt": "Decide.", "model_id": "openai/gpt-5"}
                },
            },
        }
        council["integrity"] = {"canonical_sha256": compute_canonical_sha256(council)}
        errs = validate_package_dict(council)
        self.assertTrue(any("model_id" in e for e in errs))


if __name__ == "__main__":
    unittest.main()
