# Binance USDⓈ-M 专版 5 分钟部署指南

> **摘要**：使用 `0xethanq/astra-quant-binance` 部署 Binance USDⓈ-M 永续合约节点，说明 Demo/Testnet/Live 切换与 Algo Order 保护。

## 适用范围

本指南适用于 **AstraQuant v1.1.0+**（OKX / Gate / Binance 三专版通用）。

## 核心步骤

1. 确认节点已完成初始化并处于最新稳定版本。
2. 优先在模拟盘（Demo/Sandbox）或历史回放（Replay）环境中完成验证。
3. 核对风控护栏（最大杠杆、单笔风险比例、日亏熔断）后再决定是否启用实盘。

## 风险提示

加密货币永续合约具有高杠杆与剧烈波动风险，请务必自托管密钥并独立评估策略适用性。
