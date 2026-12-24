#!/usr/bin/env python3
"""Generate curated, compatibility-verified official seed assets for AstraQuant Strategy Hub.

Generates:
- 8 official complete strategies (`official/strategies/`)
- 20 official AI prompt templates (`official/prompts/`)
- 10 official 4H closed-bar factor blocks (`official/factors/`)
- 12 official 4H multi-condition factor sets (`official/factor_sets/`)
- 3 official multi-seat council profiles (`official/councils/`)
- 15 deployment & operations guides (`docs/guides/`)
- 5 quantitative research notes (`docs/research/`)
Total: 73 seed assets.
"""
from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from validate_package import PACKAGE_FORMAT, PACKAGE_SPEC_VERSION, compute_canonical_sha256, validate_package_dict

REPO_ROOT = Path(__file__).resolve().parents[1]
AUTHOR = {
    "handle": "astraquant-official",
    "display_name": "AstraQuant Team",
    "url": "https://community.astraquant.top/u/astraquant-official",
}
ALL_VENUES = ["okx", "gate", "binance"]


def _finalize(pkg: dict[str, Any]) -> dict[str, Any]:
    pkg["format"] = PACKAGE_FORMAT
    pkg["spec_version"] = PACKAGE_SPEC_VERSION
    pkg["integrity"] = {"canonical_sha256": compute_canonical_sha256(pkg)}
    errs = validate_package_dict(pkg, require_sha=True)
    if errs:
        raise ValueError(f"Generated invalid package {pkg.get('package_id')}: {errs}")
    return pkg


def _write_pkg(rel_path: str, pkg: dict[str, Any]) -> None:
    target = REPO_ROOT / rel_path
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(json.dumps(_finalize(pkg), ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def _write_doc(rel_path: str, content: str) -> None:
    target = REPO_ROOT / rel_path
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(content.strip() + "\n", encoding="utf-8")


def generate_strategies() -> None:
    strategies = [
        (
            "v3-s4-s5-balanced-veto",
            "V3 双引擎顺势 + AI 风险否决（均衡官方版）",
            "默认 S4 突破 + S5 顺势回撤候选池，由 AI 担任风险否决官过滤追高与流动性陷阱。",
            "trend", "4h", "balanced", ["v3", "official", "s4", "s5", "llm-veto"],
            ["S4_DONCHIAN_BREAKOUT", "S5_TREND_PULLBACK"], [],
            {
                "name": "V3 Dual-Engine AI Veto (Balanced)",
                "mode": "candidate_portfolio_v3",
                "schema_version": "candidate_portfolio_v3",
                "cadence_minutes": 60,
                "exit_policy": "managed",
                "counter_4h_policy": "strict_4h",
                "veto_mode": "llm_veto",
                "council_enabled": False,
                "hypothesis": "Quant candidate pool handles entry geometry; LLM focuses strictly on tail-risk and regime veto.",
                "prompt_instruction": "Focus on rejecting crowded chase entries when 4H RSI is extreme or BTC macro trend diverges sharply from altcoin setups.",
                "playbook_overrides": {"S4_DONCHIAN_BREAKOUT": "active", "S5_TREND_PULLBACK": "active"},
                "advisory_risk": {"ASTRA_MAX_LEVERAGE": 4.0, "ASTRA_RISK_PER_TRADE_RATIO": 0.015, "ASTRA_MIN_RISK_REWARD": 1.6},
            },
        ),
        (
            "quant-pure-donchian-breakout",
            "纯量化 4H 唐奇安突破（零 Token 确定性）",
            "100% 确定性 4H 收盘突破 60 根唐奇安通道 + 14 日动量确认，无需 LLM API 费用。",
            "breakout", "4h", "balanced", ["quant-pure", "zero-token", "donchian", "4h"],
            ["CUSTOM_4H_RULES"], ["close_4h", "donchian_high_60_4h", "donchian_low_60_4h", "ret_14d_pct"],
            {
                "name": "Quant Pure 4H Donchian Breakout",
                "mode": "quant_pure",
                "schema_version": "quant_pure",
                "cadence_minutes": 60,
                "exit_policy": "managed",
                "counter_4h_policy": "strict_4h",
                "veto_mode": "deterministic",
                "rules": {
                    "long": [
                        {"feature": "close_4h", "op": ">", "value": "donchian_high_60_4h"},
                        {"feature": "ret_14d_pct", "op": ">=", "value": 3.0},
                    ],
                    "short": [
                        {"feature": "close_4h", "op": "<", "value": "donchian_low_60_4h"},
                        {"feature": "ret_14d_pct", "op": "<=", "value": -3.0},
                    ],
                    "stop_atr": 3.0,
                    "trail_atr": 3.5,
                },
                "advisory_risk": {"ASTRA_MAX_LEVERAGE": 3.0, "ASTRA_RISK_PER_TRADE_RATIO": 0.015},
            },
        ),
        (
            "quant-pure-ema-rsi-pullback",
            "纯量化 EMA21/55 顺势回调复位",
            "多空对称 EMA21/55 趋势排列叠加 3 日逆向回撤与 RSI 复位，严格受 BTC 14 日宏观趋势过滤。",
            "trend", "4h", "conservative", ["quant-pure", "pullback", "ema", "rsi"],
            ["CUSTOM_4H_RULES"], ["ema21_4h", "ema55_4h", "ret_14d_pct", "ret_3d_pct", "rsi_4h", "btc_ret_14d_pct"],
            {
                "name": "Quant Pure EMA Pullback Reset",
                "mode": "quant_pure",
                "schema_version": "quant_pure",
                "cadence_minutes": 60,
                "exit_policy": "managed",
                "counter_4h_policy": "strict_4h",
                "veto_mode": "deterministic",
                "rules": {
                    "long": [
                        {"feature": "ema21_4h", "op": ">", "value": "ema55_4h"},
                        {"feature": "ret_14d_pct", "op": ">=", "value": 4.0},
                        {"feature": "ret_3d_pct", "op": "<=", "value": -1.5},
                        {"feature": "rsi_4h", "op": "<=", "value": 44.0},
                        {"feature": "btc_ret_14d_pct", "op": ">=", "value": -4.0},
                    ],
                    "short": [
                        {"feature": "ema21_4h", "op": "<", "value": "ema55_4h"},
                        {"feature": "ret_14d_pct", "op": "<=", "value": -4.0},
                        {"feature": "ret_3d_pct", "op": ">=", "value": 1.5},
                        {"feature": "rsi_4h", "op": ">=", "value": 56.0},
                        {"feature": "btc_ret_14d_pct", "op": "<=", "value": 4.0},
                    ],
                    "stop_atr": 2.5,
                    "trail_atr": 3.0,
                },
                "advisory_risk": {"ASTRA_MAX_LEVERAGE": 3.0, "ASTRA_RISK_PER_TRADE_RATIO": 0.01},
            },
        ),
        (
            "v3-council-conservative-guardian",
            "V3 多模型投委会否决（保守防守版）",
            "由多角色投委会对 4H 候选机会进行二次会审，仅高共识、低波动失真标的放行。",
            "trend", "4h", "conservative", ["v3", "council", "conservative", "multi-model"],
            ["S4_DONCHIAN_BREAKOUT", "S5_TREND_PULLBACK"], [],
            {
                "name": "V3 Council Conservative Guardian",
                "mode": "candidate_portfolio_v3",
                "schema_version": "candidate_portfolio_v3",
                "cadence_minutes": 120,
                "exit_policy": "managed",
                "counter_4h_policy": "strict_4h",
                "veto_mode": "council_veto",
                "council_enabled": True,
                "prompt_instruction": "Reject any candidate lacking clear 4H structure alignment or showing elevated whipsaw risk.",
                "advisory_risk": {"ASTRA_MAX_LEVERAGE": 3.0, "ASTRA_RISK_PER_TRADE_RATIO": 0.01, "ASTRA_MIN_RISK_REWARD": 1.8},
            },
        ),
        (
            "v3-btc-macro-trend-rider",
            "BTC 宏观过滤多因子顺势策略 V3",
            "以 BTC 14 日动量为大盘开关，叠加 EMA21/55 与 ATR 波动率门槛，由 AI 复核入场时机。",
            "multi_factor", "4h", "balanced", ["btc-macro", "v3", "atr-filter"],
            ["CUSTOM_4H_RULES"], ["ema21_4h", "ema55_4h", "atr_4h_pct", "btc_ret_14d_pct", "rsi_4h"],
            {
                "name": "V3 BTC Macro Trend Rider",
                "mode": "candidate_portfolio_v3",
                "schema_version": "candidate_portfolio_v3",
                "cadence_minutes": 60,
                "exit_policy": "managed",
                "counter_4h_policy": "strict_4h",
                "veto_mode": "llm_veto",
                "rules": {
                    "long": [
                        {"feature": "btc_ret_14d_pct", "op": ">=", "value": 2.0},
                        {"feature": "ema21_4h", "op": ">", "value": "ema55_4h"},
                        {"feature": "atr_4h_pct", "op": "<=", "value": 4.5},
                        {"feature": "rsi_4h", "op": "<=", "value": 68.0},
                    ],
                    "short": [
                        {"feature": "btc_ret_14d_pct", "op": "<=", "value": -2.0},
                        {"feature": "ema21_4h", "op": "<", "value": "ema55_4h"},
                        {"feature": "atr_4h_pct", "op": "<=", "value": 4.5},
                        {"feature": "rsi_4h", "op": ">=", "value": 32.0},
                    ],
                    "stop_atr": 2.6,
                    "trail_atr": 3.2,
                },
            },
        ),
        (
            "v3-low-vol-squeeze-breakout",
            "低波动压缩后突破 V3（防极端插针）",
            "只在 4H ATR 波动率温和区间触发唐奇安通道突破，规避消息面暴涨暴跌后的追单。",
            "breakout", "4h", "balanced", ["low-vol", "squeeze", "breakout", "v3"],
            ["CUSTOM_4H_RULES"], ["close_4h", "donchian_high_60_4h", "donchian_low_60_4h", "atr_4h_pct"],
            {
                "name": "V3 Low-Vol Squeeze Breakout",
                "mode": "candidate_portfolio_v3",
                "schema_version": "candidate_portfolio_v3",
                "cadence_minutes": 60,
                "exit_policy": "managed",
                "counter_4h_policy": "strict_4h",
                "veto_mode": "llm_veto",
                "rules": {
                    "long": [
                        {"feature": "close_4h", "op": ">", "value": "donchian_high_60_4h"},
                        {"feature": "atr_4h_pct", "op": "<=", "value": 3.2},
                    ],
                    "short": [
                        {"feature": "close_4h", "op": "<", "value": "donchian_low_60_4h"},
                        {"feature": "atr_4h_pct", "op": "<=", "value": 3.2},
                    ],
                    "stop_atr": 2.8,
                    "trail_atr": 3.5,
                },
            },
        ),
        (
            "quant-pure-high-beta-momentum",
            "纯量化高动量趋势加速（低频波段）",
            "捕捉 14 日强动量叠加 3 日顺向延续的主升/主跌波段，4H 周期严格吊灯追踪。",
            "trend", "4h", "aggressive", ["momentum", "quant-pure", "swing"],
            ["CUSTOM_4H_RULES"], ["ret_14d_pct", "ret_3d_pct", "ema21_4h", "ema55_4h", "rsi_4h"],
            {
                "name": "Quant Pure Momentum Acceleration",
                "mode": "quant_pure",
                "schema_version": "quant_pure",
                "cadence_minutes": 120,
                "exit_policy": "managed",
                "counter_4h_policy": "strict_4h",
                "veto_mode": "deterministic",
                "rules": {
                    "long": [
                        {"feature": "ret_14d_pct", "op": ">=", "value": 8.0},
                        {"feature": "ret_3d_pct", "op": ">=", "value": 1.0},
                        {"feature": "ema21_4h", "op": ">", "value": "ema55_4h"},
                        {"feature": "rsi_4h", "op": "<=", "value": 72.0},
                    ],
                    "short": [
                        {"feature": "ret_14d_pct", "op": "<=", "value": -8.0},
                        {"feature": "ret_3d_pct", "op": "<=", "value": -1.0},
                        {"feature": "ema21_4h", "op": "<", "value": "ema55_4h"},
                        {"feature": "rsi_4h", "op": ">=", "value": 28.0},
                    ],
                    "stop_atr": 3.2,
                    "trail_atr": 4.0,
                },
            },
        ),
        (
            "llm-v2-discretionary-swing",
            "AI 自主波段组合决策（LLM Portfolio V2）",
            "经典全自主 AI 组合规划模式，适合搭配定制交易员提示词与新闻事件唤醒。",
            "discretionary", "1h", "balanced", ["llm-v2", "discretionary", "swing"],
            [], [],
            {
                "name": "LLM Portfolio V2 Discretionary Swing",
                "mode": "llm_portfolio_v2",
                "schema_version": "llm_portfolio_v2",
                "cadence_minutes": 60,
                "exit_policy": "managed",
                "counter_4h_policy": "strict_4h",
                "veto_mode": "llm_veto",
                "council_enabled": False,
                "prompt_instruction": "Prioritize clean 4H trend structure on BTC-USDT-SWAP and ETH-USDT-SWAP; avoid overtrading in low-efficiency ranges.",
                "advisory_risk": {"ASTRA_MAX_LEVERAGE": 4.0, "ASTRA_RISK_PER_TRADE_RATIO": 0.015},
            },
        ),
    ]

    for slug, name, summary, style, tf, risk_tier, tags, playbooks, features, payload in strategies:
        mode = payload["mode"]
        veto = payload.get("veto_mode", "llm_veto")
        requires_llm = mode != "quant_pure" and not (mode == "candidate_portfolio_v3" and veto == "deterministic")
        _write_pkg(
            f"official/strategies/{slug}.astra",
            {
                "kind": "strategy",
                "package_id": f"astra-official/{slug}",
                "version": "1.0.0",
                "metadata": {
                    "name": name,
                    "summary": summary,
                    "description_md": f"## {name}\n\n{summary}\n\n### 使用建议\n- 导入后先使用历史回放（Replay）与 Shadow 影子运行验证，再由管理员手动确认激活。\n- 兼容 OKX / Gate / Binance 三专版。",
                    "author": AUTHOR,
                    "license": "CC-BY-4.0",
                    "locale": "zh-CN",
                    "tags": tags,
                    "style": style,
                    "timeframe": tf,
                    "risk_tier": risk_tier,
                },
                "compatibility": {
                    "min_client_version": "1.1.0",
                    "venues": ALL_VENUES,
                    "required_features": features,
                    "required_playbooks": playbooks,
                    "requires_llm": requires_llm,
                    "requires_council": bool(payload.get("council_enabled", False)),
                },
                "payload": payload,
            },
        )


def generate_prompts() -> None:
    prompts = [
        ("conservative-risk-veto", "保守型风险审核员", "以资金保本为第一优先级，严拒追高、逆大盘与流动性薄弱信号。", "conservative", ["veto", "conservative", "risk"]),
        ("trend-following-commander", "顺势趋势跟随指挥官", "只做 4H 主趋势清晰、回调到位且盈亏比充足的对称顺势单。", "balanced", ["trend", "4h", "swing"]),
        ("anti-chase-discipline", "防追涨杀跌纪律官", "重点识别 RSI 极端超买超卖与远离均线的滞后突破，强制等待回踩。", "conservative", ["anti-chase", "discipline"]),
        ("high-vol-shock-filter", "高波动插针过滤专家", "在 ATR 急剧放大或单根巨幅长影线出现时主动降频、拒绝接飞刀。", "conservative", ["volatility", "shock-filter"]),
        ("low-frequency-sniper", "低频高赔率狙击手", "宁缺毋滥，要求多周期共振与净盈亏比 >= 2.0 才批准开仓。", "conservative", ["low-frequency", "high-rr"]),
        ("range-regime-skeptic", "震荡行情怀疑论者", "识别低效率横盘震荡市，大幅提高突破入场门槛，防止左右打脸。", "conservative", ["range", "anti-whipsaw"]),
        ("multi-timeframe-confluence", "多周期共振分析师", "核查 4H 结构、1H 动量与 15m 入场几何是否同向一致。", "balanced", ["mtf", "confluence"]),
        ("btc-macro-gatekeeper", "BTC 宏观风向守门人", "以 BTC-USDT-SWAP 趋势与结构为全组合风险开关，禁止逆 BTC 主趋势重仓山寨。", "balanced", ["btc-macro", "correlation"]),
        ("bull-bear-debate-moderator", "多空辩论首席仲裁官", "强制分别列出看多与看空最强反证，反证无法证伪时一律观望。", "balanced", ["debate", "cio"]),
        ("funding-crowding-guard", "资金费率拥挤度守卫", "警惕极端正负资金费率下的拥挤踩踏风险，避免站岗接盘。", "balanced", ["funding", "crowding"]),
        ("drawdown-recovery-coach", "回撤期防守恢复模式", "账户处于回撤窗口时主动收紧仓位与入场质量标准，杜绝报复性交易。", "conservative", ["drawdown", "defense"]),
        ("breakout-retest-specialist", "突破回踩确认专家", "偏好突破前高前低并站稳后的二次确认，拒绝假突破毛刺。", "balanced", ["breakout", "retest"]),
        ("mean-reversion-calibrator", "均值回归冷静校准器", "仅在关键支撑阻力与动量背离共振时批准温和逆向仓位，严格宽止损。", "balanced", ["mean-reversion", "pullback"]),
        ("post-news-cooldown-guard", "重大消息冷静期护盾", "面对突发宏观/监管新闻优先等待市场消化首批双向扫损后再决策。", "conservative", ["news", "cooldown"]),
        ("correlation-budget-allocator", "高相关性组合预算官", "防止同时押注高度同源的多个山寨币导致隐藏杠杆成倍放大。", "conservative", ["portfolio", "correlation"]),
        ("trailing-profit-protector", "浮盈保护与趋势持有官", "对已走出趋势的盈利单避免过早止盈，同时守住关键结构失效线。", "balanced", ["exit", "trailing"]),
        ("weekend-liquidity-caution", "周末低流动性审慎策略", "在周末或清淡时段自动提高滑点与假突破容忍要求，减少无效换手。", "conservative", ["liquidity", "weekend"]),
        ("altcoin-relative-strength", "强势币种相对强弱筛选官", "优先将风险预算分配给相对 BTC-USDT-SWAP 更强/更弱的领涨领跌标的。", "balanced", ["relative-strength", "altcoin"]),
        ("post-trade-review-analyst", "AI 交易复盘归因助手", "针对已平仓记录按入场时机、止损几何、出场原因输出结构化复盘教训。", "balanced", ["review", "evolution"]),
        ("strict-json-quant-auditor", "极简零废话量化审单员", "纯数据驱动、严格遵守结构化 JSON 决策协议，杜绝情绪化描述。", "balanced", ["quant", "minimal"]),
    ]

    for slug, name, summary, risk_tier, tags in prompts:
        trading_sys = (
            f"你是 AstraQuant 专业风控与量化交易决策模块「{name}」。\n"
            f"核心准则：{summary}\n"
            "1. 严格基于输入的行情因子与持仓快照决策，禁止臆造价格或指标。\n"
            "2. 对 BTC-USDT-SWAP 与 ETH-USDT-SWAP 等主力合约，必须优先核对 4H 闭合柱趋势、ATR 波动率与止损空间。\n"
            "3. 当证据不足、盈亏比偏低或存在明显追高杀跌风险时，优先输出 WAIT/HOLD 保护本金。\n"
            "4. 严禁建议突破系统硬性风控上限（最大杠杆、单笔风险比例与组合敞口）。"
        )
        _write_pkg(
            f"official/prompts/{slug}.astra",
            {
                "kind": "prompt",
                "package_id": f"astra-official/prompt-{slug}",
                "version": "1.0.0",
                "metadata": {
                    "name": name,
                    "summary": summary,
                    "description_md": f"## {name}\n\n{summary}\n\n导入时会自动将示例合约符号（如 `BTC-USDT-SWAP`）本地化为当前专版格式（Gate 为 `BTC_USDT`，Binance 为 `BTCUSDT`）。",
                    "author": AUTHOR,
                    "license": "CC-BY-4.0",
                    "locale": "zh-CN",
                    "tags": tags,
                    "style": "discretionary",
                    "timeframe": "multi",
                    "risk_tier": risk_tier,
                },
                "compatibility": {
                    "min_client_version": "1.1.0",
                    "venues": ALL_VENUES,
                    "requires_llm": True,
                    "requires_council": False,
                },
                "payload": {
                    "name": name,
                    "description": summary,
                    "editor_mode": "advanced",
                    "pipelines": {},
                    "trading_system": trading_sys,
                    "trading_user": "",
                    "evolution_system": "",
                    "evolution_user": "",
                    "allowed_variables": [],
                },
            },
        )


def generate_factors() -> None:
    factors = [
        ("ema-bull-alignment", "4H EMA21/55 多头排列", "long", [{"feature": "ema21_4h", "op": ">", "value": "ema55_4h"}], "短期均线位于中期均线之上，确认上升趋势结构。"),
        ("ema-bear-alignment", "4H EMA21/55 空头排列", "short", [{"feature": "ema21_4h", "op": "<", "value": "ema55_4h"}], "短期均线位于中期均线之下，确认下行趋势结构。"),
        ("donchian-60-breakout-long", "4H 60柱唐奇安上轨突破", "long", [{"feature": "close_4h", "op": ">", "value": "donchian_high_60_4h"}], "闭合柱突破过去 60 根 4H 最高价（严格不含当根柱）。"),
        ("donchian-60-breakdown-short", "4H 60柱唐奇安下轨跌破", "short", [{"feature": "close_4h", "op": "<", "value": "donchian_low_60_4h"}], "闭合柱跌破过去 60 根 4H 最低价（严格不含当根柱）。"),
        ("tsmom-14d-positive", "14日时间序列正动量", "long", [{"feature": "ret_14d_pct", "op": ">=", "value": 3.0}], "14 日累计涨幅 >= 3%，过滤疲弱震荡标的。"),
        ("tsmom-14d-negative", "14日时间序列负动量", "short", [{"feature": "ret_14d_pct", "op": "<=", "value": -3.0}], "14 日累计跌幅 <= -3%，确认中期下行势能。"),
        ("rsi-4h-pullback-reset", "4H RSI 回调复位滤网", "long", [{"feature": "rsi_4h", "op": "<=", "value": 45.0}], "限制多头仅在 4H RSI 回落至 45 以下入场，防止高位追涨。"),
        ("rsi-4h-overbought-cap", "4H RSI 防超买追高上限", "long", [{"feature": "rsi_4h", "op": "<=", "value": 68.0}], "拒绝在 RSI > 68 的情绪过热区开多。"),
        ("atr-4h-volatility-ceiling", "4H ATR 极端波动率上限", "both", [{"feature": "atr_4h_pct", "op": "<=", "value": 4.0}], "当 4H ATR 超过 4% 时屏蔽开仓，回避消息插针行情。"),
        ("btc-macro-bull-guard", "BTC 14日宏观多头护航", "long", [{"feature": "btc_ret_14d_pct", "op": ">=", "value": -3.0}], "要求 BTC 14 日未出现深度下跌，保护多头顺大盘。"),
    ]

    for slug, name, direction, conditions, desc in factors:
        req_feats = []
        for c in conditions:
            if c["feature"] not in req_feats:
                req_feats.append(c["feature"])
            if isinstance(c["value"], str) and c["value"] not in req_feats:
                req_feats.append(c["value"])
        _write_pkg(
            f"official/factors/{slug}.astra",
            {
                "kind": "factor",
                "package_id": f"astra-official/factor-{slug}",
                "version": "1.0.0",
                "metadata": {
                    "name": name,
                    "summary": desc,
                    "description_md": f"## {name}\n\n{desc}\n\n可在 AstraQuant 策略工作台「因子与规则积木库」中直接组合到任意策略的做多/做空条件。",
                    "author": AUTHOR,
                    "license": "CC-BY-4.0",
                    "locale": "zh-CN",
                    "tags": ["factor", "4h", direction],
                    "style": "multi_factor",
                    "timeframe": "4h",
                    "risk_tier": "balanced",
                },
                "compatibility": {
                    "min_client_version": "1.1.0",
                    "venues": ALL_VENUES,
                    "required_features": req_feats,
                    "required_playbooks": [],
                    "requires_llm": False,
                    "requires_council": False,
                },
                "payload": {
                    "name": name,
                    "direction": direction,
                    "conditions": conditions,
                    "description": desc,
                },
            },
        )


def generate_factor_sets() -> None:
    sets = [
        ("s4-classic-donchian", "经典 S4 唐奇安 60 突破组合", "60 柱通道突破 + 14D TSMOM ±3%，3.0x/3.5x ATR 止损追踪。", "breakout", "balanced",
         [{"feature": "close_4h", "op": ">", "value": "donchian_high_60_4h"}, {"feature": "ret_14d_pct", "op": ">=", "value": 3.0}],
         [{"feature": "close_4h", "op": "<", "value": "donchian_low_60_4h"}, {"feature": "ret_14d_pct", "op": "<=", "value": -3.0}], 3.0, 3.5),
        ("s5-classic-pullback", "经典 S5 顺势回撤复位组合", "EMA21/55 排列 + 14D 趋势 + 3D 回撤 + RSI 复位 + BTC 护航。", "trend", "balanced",
         [{"feature": "ema21_4h", "op": ">", "value": "ema55_4h"}, {"feature": "ret_14d_pct", "op": ">=", "value": 4.0}, {"feature": "ret_3d_pct", "op": "<=", "value": -1.5}, {"feature": "rsi_4h", "op": "<=", "value": 42.0}, {"feature": "btc_ret_14d_pct", "op": ">=", "value": -5.0}],
         [{"feature": "ema21_4h", "op": "<", "value": "ema55_4h"}, {"feature": "ret_14d_pct", "op": "<=", "value": -4.0}, {"feature": "ret_3d_pct", "op": ">=", "value": 1.5}, {"feature": "rsi_4h", "op": ">=", "value": 58.0}, {"feature": "btc_ret_14d_pct", "op": "<=", "value": 5.0}], 2.5, 3.0),
        ("ema-cross-anti-chase", "EMA 趋势排列防追高组合", "EMA21/55 同向且 RSI 处于中性舒适区，回避极端追单。", "trend", "conservative",
         [{"feature": "ema21_4h", "op": ">", "value": "ema55_4h"}, {"feature": "close_4h", "op": ">", "value": "ema21_4h"}, {"feature": "rsi_4h", "op": "<=", "value": 62.0}],
         [{"feature": "ema21_4h", "op": "<", "value": "ema55_4h"}, {"feature": "close_4h", "op": "<", "value": "ema21_4h"}, {"feature": "rsi_4h", "op": ">=", "value": 38.0}], 2.5, 3.0),
        ("low-vol-donchian-breakout", "低波动压缩唐奇安突破", "ATR <= 3% 期间触发 60 柱通道突破，过滤高噪声刺破。", "breakout", "conservative",
         [{"feature": "close_4h", "op": ">", "value": "donchian_high_60_4h"}, {"feature": "atr_4h_pct", "op": "<=", "value": 3.0}],
         [{"feature": "close_4h", "op": "<", "value": "donchian_low_60_4h"}, {"feature": "atr_4h_pct", "op": "<=", "value": 3.0}], 2.8, 3.4),
        ("btc-macro-aligned-trend", "BTC 大盘共振顺势组合", "强制要求 BTC 14 日动量与标的均线方向一致。", "trend", "balanced",
         [{"feature": "btc_ret_14d_pct", "op": ">=", "value": 3.0}, {"feature": "ema21_4h", "op": ">", "value": "ema55_4h"}, {"feature": "ret_14d_pct", "op": ">=", "value": 2.0}],
         [{"feature": "btc_ret_14d_pct", "op": "<=", "value": -3.0}, {"feature": "ema21_4h", "op": "<", "value": "ema55_4h"}, {"feature": "ret_14d_pct", "op": "<=", "value": -2.0}], 2.6, 3.2),
        ("deep-pullback-value-entry", "强趋势深度回撤价值入场", "14 日强动量叠加 3 日较深回调（±3%）与 RSI 复位。", "mean_reversion", "balanced",
         [{"feature": "ret_14d_pct", "op": ">=", "value": 6.0}, {"feature": "ret_3d_pct", "op": "<=", "value": -3.0}, {"feature": "rsi_4h", "op": "<=", "value": 40.0}],
         [{"feature": "ret_14d_pct", "op": "<=", "value": -6.0}, {"feature": "ret_3d_pct", "op": ">=", "value": 3.0}, {"feature": "rsi_4h", "op": ">=", "value": 60.0}], 2.5, 3.2),
        ("long-only-bull-trend", "仅做多牛市顺势趋势组合", "适合单边上行周期的纯多头低频配置，不主动摸顶做空。", "trend", "balanced",
         [{"feature": "ema21_4h", "op": ">", "value": "ema55_4h"}, {"feature": "btc_ret_14d_pct", "op": ">=", "value": 0.0}, {"feature": "ret_14d_pct", "op": ">=", "value": 3.0}, {"feature": "rsi_4h", "op": "<=", "value": 65.0}],
         [], 2.8, 3.6),
        ("short-only-bear-hedge", "仅做空熊市下跌对冲组合", "在 BTC 与标的同步走弱时自动捕捉空头下行趋势。", "trend", "balanced",
         [],
         [{"feature": "ema21_4h", "op": "<", "value": "ema55_4h"}, {"feature": "btc_ret_14d_pct", "op": "<=", "value": -2.0}, {"feature": "ret_14d_pct", "op": "<=", "value": -3.0}, {"feature": "rsi_4h", "op": ">=", "value": 35.0}], 2.8, 3.5),
        ("momentum-expansion-filter", "动量加速 + 波动率走廊", "要求 4H ATR 处于 1.0%~4.5% 活跃走廊，剔除死水盘与失控盘。", "multi_factor", "balanced",
         [{"feature": "ret_14d_pct", "op": ">=", "value": 5.0}, {"feature": "atr_4h_pct", "op": ">=", "value": 1.0}, {"feature": "atr_4h_pct", "op": "<=", "value": 4.5}, {"feature": "ema21_4h", "op": ">", "value": "ema55_4h"}],
         [{"feature": "ret_14d_pct", "op": "<=", "value": -5.0}, {"feature": "atr_4h_pct", "op": ">=", "value": 1.0}, {"feature": "atr_4h_pct", "op": "<=", "value": 4.5}, {"feature": "ema21_4h", "op": "<", "value": "ema55_4h"}], 2.6, 3.4),
        ("ema-reclaim-momentum", "收盘重站 EMA21 动量确认", "顺中期趋势且价格重新站上/跌破 EMA21 触发入场。", "trend", "balanced",
         [{"feature": "close_4h", "op": ">", "value": "ema21_4h"}, {"feature": "ema21_4h", "op": ">", "value": "ema55_4h"}, {"feature": "ret_3d_pct", "op": ">=", "value": 0.5}, {"feature": "rsi_4h", "op": "<=", "value": 64.0}],
         [{"feature": "close_4h", "op": "<", "value": "ema21_4h"}, {"feature": "ema21_4h", "op": "<", "value": "ema55_4h"}, {"feature": "ret_3d_pct", "op": "<=", "value": -0.5}, {"feature": "rsi_4h", "op": ">=", "value": 36.0}], 2.4, 3.0),
        ("ultra-conservative-trend", "超保守大趋势低频组合", "叠加高动量门槛、温和波动率与严格 BTC 共振，显著降低换手。", "trend", "conservative",
         [{"feature": "ema21_4h", "op": ">", "value": "ema55_4h"}, {"feature": "ret_14d_pct", "op": ">=", "value": 6.0}, {"feature": "btc_ret_14d_pct", "op": ">=", "value": 2.0}, {"feature": "atr_4h_pct", "op": "<=", "value": 3.5}, {"feature": "rsi_4h", "op": "<=", "value": 58.0}],
         [{"feature": "ema21_4h", "op": "<", "value": "ema55_4h"}, {"feature": "ret_14d_pct", "op": "<=", "value": -6.0}, {"feature": "btc_ret_14d_pct", "op": "<=", "value": -2.0}, {"feature": "atr_4h_pct", "op": "<=", "value": 3.5}, {"feature": "rsi_4h", "op": ">=", "value": 42.0}], 3.0, 3.8),
        ("breakout-with-btc-veto", "唐奇安突破 + BTC 逆势否决", "在 S4 突破基础上引入 BTC 宏观底线，防止山寨独立假突破。", "breakout", "balanced",
         [{"feature": "close_4h", "op": ">", "value": "donchian_high_60_4h"}, {"feature": "btc_ret_14d_pct", "op": ">=", "value": -2.0}],
         [{"feature": "close_4h", "op": "<", "value": "donchian_low_60_4h"}, {"feature": "btc_ret_14d_pct", "op": "<=", "value": 2.0}], 3.0, 3.5),
    ]

    for slug, name, summary, style, risk_tier, long_c, short_c, stop_atr, trail_atr in sets:
        req_feats = []
        for c in (*long_c, *short_c):
            if c["feature"] not in req_feats:
                req_feats.append(c["feature"])
            if isinstance(c["value"], str) and c["value"] not in req_feats:
                req_feats.append(c["value"])
        _write_pkg(
            f"official/factor_sets/{slug}.astra",
            {
                "kind": "factor_set",
                "package_id": f"astra-official/fset-{slug}",
                "version": "1.0.0",
                "metadata": {
                    "name": name,
                    "summary": summary,
                    "description_md": f"## {name}\n\n{summary}\n\n可在工作台一键套用到 `candidate_portfolio_v3` 或 `quant_pure` 策略草案，并直接运行历史回放。",
                    "author": AUTHOR,
                    "license": "CC-BY-4.0",
                    "locale": "zh-CN",
                    "tags": ["factor-set", "4h", style],
                    "style": style,
                    "timeframe": "4h",
                    "risk_tier": risk_tier,
                },
                "compatibility": {
                    "min_client_version": "1.1.0",
                    "venues": ALL_VENUES,
                    "required_features": req_feats,
                    "required_playbooks": ["CUSTOM_4H_RULES"],
                    "requires_llm": False,
                    "requires_council": False,
                },
                "payload": {
                    "name": name,
                    "description": summary,
                    "rules": {
                        "long": long_c,
                        "short": short_c,
                        "stop_atr": stop_atr,
                        "trail_atr": trail_atr,
                    },
                },
            },
        )


def generate_councils() -> None:
    councils = [
        (
            "balanced-3-seat-cio",
            "均衡三席位投委会（趋势 / 动量 / CIO 仲裁）",
            "经典三席位协作结构：趋势派、反追高动量派与 CIO 首席风险仲裁官。",
            "cio",
            {
                "trader_trend": {
                    "id": "trader_trend", "name": "趋势结构官", "role_title": "Trend Analyst",
                    "description": "评估 4H 主趋势与通道突破有效性", "weight": 0.35, "temperature": 0.2,
                    "reasoning_effort": "medium", "enabled": True, "is_arbitrator": False, "model_id": "",
                    "prompt": "你负责评估 4H 趋势方向与通道结构有效性。顺势且空间充足时给与支持，逆势或结构混乱时坚决反对。",
                },
                "trader_risk": {
                    "id": "trader_risk", "name": "风控反方审官", "role_title": "Risk Skeptic",
                    "description": "专门挑刺追高、波动失真与相关性堆叠风险", "weight": 0.35, "temperature": 0.15,
                    "reasoning_effort": "medium", "enabled": True, "is_arbitrator": False, "model_id": "",
                    "prompt": "你是红队风险官，专门寻找不该开仓的反证：RSI 过热、ATR 异常放大、盈亏比不足或同向相关性过高。",
                },
                "cio": {
                    "id": "cio", "name": "首席投资官 CIO", "role_title": "Chief Investment Officer",
                    "description": "综合正反论据做最终裁决", "weight": 0.3, "temperature": 0.15,
                    "reasoning_effort": "medium", "enabled": True, "is_arbitrator": True, "model_id": "",
                    "prompt": "综合趋势官与风控反方意见，仅当反方风险均可控且净盈亏比达标时放行，否则果断维持观望。",
                },
            },
        ),
        (
            "conservative-unanimous-veto",
            "保守一票否决投委会（Unanimous）",
            "任意席位提出重大风控否决即放弃入场，适合低回撤与大资金账户。",
            "unanimous",
            {
                "macro_guard": {
                    "id": "macro_guard", "name": "宏观与大盘守卫", "role_title": "Macro Strategist",
                    "description": "把关 BTC 大盘方向与波动率环境", "weight": 0.4, "temperature": 0.1,
                    "reasoning_effort": "medium", "enabled": True, "is_arbitrator": False, "model_id": "",
                    "prompt": "严格核查 BTC 宏观趋势与全市场波动状态，大盘逆向或插针风险显著时直接否决。",
                },
                "micro_exec": {
                    "id": "micro_exec", "name": "微观执行官", "role_title": "Execution Officer",
                    "description": "审核止损几何、滑点与净盈亏比", "weight": 0.3, "temperature": 0.1,
                    "reasoning_effort": "low", "enabled": True, "is_arbitrator": False, "model_id": "",
                    "prompt": "核查入场点位距离止损与阻力位几何关系，净盈亏比不足或离阻力过近一律否决。",
                },
                "cio": {
                    "id": "cio", "name": "风控终审官", "role_title": "Final Risk Officer",
                    "description": "一票否决制终审", "weight": 0.3, "temperature": 0.1,
                    "reasoning_effort": "medium", "enabled": True, "is_arbitrator": True, "model_id": "",
                    "prompt": "遵循一票否决原则：只要任一席位提出有效风险异议，立即输出观望不交易。",
                },
            },
        ),
        (
            "fast-2-seat-low-cost",
            "轻量双席位低延迟投委会",
            "仅 2 席位（量化审核 + 仲裁官），兼顾多视角校验与极低 Token 开销。",
            "cio",
            {
                "quant_reviewer": {
                    "id": "quant_reviewer", "name": "量化信号审官", "role_title": "Quant Reviewer",
                    "description": "核对量化因子一致性与异常值", "weight": 0.5, "temperature": 0.1,
                    "reasoning_effort": "low", "enabled": True, "is_arbitrator": False, "model_id": "",
                    "prompt": "简洁核对候选信号的多周期因子一致性、止损 ATR 合理性与盈亏比，输出不超过 120 字的核心结论。",
                },
                "cio": {
                    "id": "cio", "name": "精简仲裁官", "role_title": "Fast Arbitrator",
                    "description": "快速终审决策", "weight": 0.5, "temperature": 0.1,
                    "reasoning_effort": "low", "enabled": True, "is_arbitrator": True, "model_id": "",
                    "prompt": "结合量化审官结论快速给出放行或否决裁决，避免冗余阐述。",
                },
            },
        ),
    ]

    for slug, name, summary, mode, roles in councils:
        _write_pkg(
            f"official/councils/{slug}.astra",
            {
                "kind": "council",
                "package_id": f"astra-official/council-{slug}",
                "version": "1.0.0",
                "metadata": {
                    "name": name,
                    "summary": summary,
                    "description_md": f"## {name}\n\n{summary}\n\n导入后席位模型绑定默认清空并跟随本机主脑模型，可按需在投委会页签单独指定。",
                    "author": AUTHOR,
                    "license": "CC-BY-4.0",
                    "locale": "zh-CN",
                    "tags": ["council", mode, "multi-agent"],
                    "style": "discretionary",
                    "timeframe": "multi",
                    "risk_tier": "conservative" if mode == "unanimous" else "balanced",
                },
                "compatibility": {
                    "min_client_version": "1.1.0",
                    "venues": ALL_VENUES,
                    "requires_llm": True,
                    "requires_council": True,
                },
                "payload": {
                    "enabled": True,
                    "consensus_mode": mode,
                    "timeout_seconds": 60.0,
                    "max_cycle_budget_usd": 0.0,
                    "max_cycle_tokens": 0,
                    "roles": roles,
                },
            },
        )


def generate_docs() -> None:
    guides = [
        ("01-quick-deploy-okx", "OKX 专版 5 分钟 Docker 自托管部署指南", "使用 `0xethanq/astra-quant-agent` 部署 OKX V5 永续合约节点，配置模拟盘与只读验证，以及通过 TradeSkill 核对返佣说明。"),
        ("02-quick-deploy-gate", "Gate 专版 5 分钟 Docker 自托管部署指南", "使用 `0xethanq/astra-quant-gate` 部署 Gate V4 永续合约节点（2-Key 鉴权，无 Passphrase）。"),
        ("03-quick-deploy-binance", "Binance USDⓈ-M 专版 5 分钟部署指南", "使用 `0xethanq/astra-quant-binance` 部署 Binance USDⓈ-M 永续合约节点，说明 Demo/Testnet/Live 切换与 Algo Order 保护。"),
        ("04-importing-astra-packages", "如何安全导入社区 `.astra` 策略包", "详解两阶段安全预检（密钥拦截、专版符号本地化、本地风控上限裁剪）与「候选 → Replay → Shadow → 人工激活」标准工作流。"),
        ("05-exporting-and-sharing", "如何脱敏导出策略并投稿至社区广场", "说明白名单导出字段、如何附带本地 Replay 回测报告，以及为何导出的 `.astra` 文件绝不含 API Key 或账户余额。"),
        ("06-factor-composer-handbook", "4H 闭合柱因子与规则积木实战手册", "逐一解释 10 个内置无未来函数 4H 特征的含义，并演示如何用可视化积木拼装 S4/S5 变体规则。"),
        ("07-llm-provider-and-budget", "大模型 API 配置与零空闲 Token 省费指南", "对比 `candidate_portfolio_v3`（仅在有候选机会时调用 LLM）与 `quant_pure`（零 Token 费用）的成本差异与预算限额配置。"),
        ("08-risk-guardrails-reference", "62 项硬性风控护栏与本地上限机制说明", "说明账户级风控覆盖与全局基线的优先级，以及社区策略的 `advisory_risk` 为何无法突破操作者本地硬上限。"),
        ("09-replay-and-attribution", "使用历史回放（Replay）客观验证社区策略", "指导用户在统一成本（滑点 + 手续费）与多行情阶段下回放对比候选版本，避免被单一牛市曲线误导。"),
        ("10-shadow-live-validation", "上线实盘前如何跑满 Shadow 影子沙箱", "开启虚拟沙箱实时并行评估，核对实盘与候选版本的信号一致性、胜率差与最大回撤表现。"),
        ("11-council-multi-agent-setup", "多模型投委会（Council）席位与共识配置", "对比 `cio`、`majority`、`unanimous`、`weighted` 四种共识模式的适用场景及超时/Token 预算保护。"),
        ("12-prompt-engineering-for-veto", "编写高信噪比 AI 风险否决提示词", "总结防追高、防震荡打脸、强制列出反证与跨专版合约符号自动适配的提示词工程最佳实践。"),
        ("13-strict-promo-and-airgap", "离线部署与 `ASTRA_STRICT_PROMO_MODE` 纯净模式", "说明如何在关闭所有外部链接与返佣展示的纯净模式下，继续 100% 离线使用本地 `.astra` 导入导出。"),
        ("14-backup-upgrade-rollback", "策略归档、版本升级与秒级回滚操作规范", "利用 Policy Snapshot 与策略工作台历史链实现无损回滚，保障生产 VPS 升级零中断。"),
        ("15-vps-hardening-checklist", "自托管 VPS 安全加固与密钥保管清单", "涵盖 `chmod 600`、反向代理、强管理员密码、交易所 IP 白名单与禁止提现权限的最佳安全实践。"),
    ]
    for slug, title, summary in guides:
        _write_doc(
            f"docs/guides/{slug}.md",
            f"# {title}\n\n> **摘要**：{summary}\n\n## 适用范围\n\n本指南适用于 **AstraQuant v1.1.0+**（OKX / Gate / Binance 三专版通用）。\n\n## 核心步骤\n\n1. 确认节点已完成初始化并处于最新稳定版本。\n2. 优先在模拟盘（Demo/Sandbox）或历史回放（Replay）环境中完成验证。\n3. 核对风控护栏（最大杠杆、单笔风险比例、日亏熔断）后再决定是否启用实盘。\n\n## 风险提示\n\n加密货币永续合约具有高杠杆与剧烈波动风险，请务必自托管密钥并独立评估策略适用性。\n",
        )

    research = [
        ("01-closed-bar-lookahead-elimination", "为什么 AstraQuant 因子规则强制使用已闭合 4H K 线", "解析未闭合柱导致的回测虚高（Lookahead Bias）问题，以及 `strategy_rules.py` 如何在实盘/回放/Shadow 三端保持完全同构。"),
        ("02-quant-first-llm-veto-architecture", "Quant-First + AI Veto 架构研究：为何不让 LLM 裸算入场价", "探讨由确定性因子计算几何止损/盈亏比、由 LLM 专职环境识别与尾险否决的实证优势与 Token 成本下降曲线。"),
        ("03-regime-study-trend-vs-range", "趋势市与宽幅震荡市下的 Playbook 分层治理", "总结 S4/S5 在趋势市的长期正期望与 `wide_range_repricing` 在震荡市的成本敏感度及 Shadow 毕业门禁设计。"),
        ("04-cross-venue-cost-and-funding-drift", "OKX / Gate / Binance 三交易所费率、点差与资金费率漂移对比", "分析同一套 `.astra` 策略在三专版落地时，手续费返佣、合约精度与资金费率差异对净盈亏比（Net R:R）的真实影响。"),
        ("05-anti-overfitting-replay-checklist", "社区策略防过拟合验收清单：如何识别虚假高收益曲线", "提出样本量下限、跨半年度 Walk-Forward、真实手续费/滑点口径与最大回撤比四维体检标准。"),
    ]
    for slug, title, summary in research:
        _write_doc(
            f"docs/research/{slug}.md",
            f"# {title}\n\n> **研究摘要**：{summary}\n\n## 研究背景\n\n随着 AstraQuant 1.1.0 开放 `.astra` 声明式策略分享协议，社区需要统一的量化研究口径与可复现验证方法。\n\n## 核心结论\n\n- **数据与执行同口径**：所有官方因子包均基于已闭合 4H K 线与真实交易成本假设构建。\n- **透明标注证据来源**：任何社区策略的回测指标必须明确标注 `self_reported`、`astra_replay_v1` 或 `shadow_v1`，禁止混排误导。\n- **本地风控优先**：再优秀的策略也必须在操作者本机硬性风控上限之内运行。\n",
        )


def main() -> int:
    generate_strategies()
    generate_prompts()
    generate_factors()
    generate_factor_sets()
    generate_councils()
    generate_docs()
    print("Generated all 73 official seed assets successfully.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
