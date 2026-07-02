# 11 Implementation Plan

## 设计目标

定义 Phase 1 到 Phase 3 的实现顺序，避免在设计审核未确认前提前实现真实写入或外部访问。

## 具体方案

Phase 1：fixture/mock dry-run

- 创建 Python 项目骨架、配置模型、timezone 解析、时间窗口生成。
- 使用 fixture/mock 天气数据完成 96 点 PV forecast。
- 可以实现 OpenMeteoClient 接口和请求参数构造，但验收路径不得真实联网。
- 实现 CLI dry-run 摘要输出：summary + first 3 + last 3 forecast points。
- 不访问真实 Open-Meteo，不连接 Tablestore，不加载真实凭证，不写任何行。

Phase 2A：real Open-Meteo live dry-run

- 接入真实 Open-Meteo client。
- 验证请求参数、解析、字段缺失降级和 96 点预测。
- 不连接 Tablestore，不加载真实凭证，不写任何行。

Phase 2B：Tablestore auto create and real write

- 实现凭证加载器。
- 实现 Tablestore client wrapper、schema 检查、自动建表和 batch write。
- 接入真实运行路径。
- Open-Meteo 完全失败时写 raw error、fallback weather points、clear-sky PV forecast。

Phase 3：tests, README, security cleanup

- 补齐 pytest 和 ruff。
- 补齐 README、`.env.example`、`config/site.example.yaml`、`config/secrets/README.md`。
- 检查 `.gitignore` 和真实凭证泄露风险。

## 关键约束

- Phase 0 只写设计审核文档。
- Phase 1 不写 Tablestore。
- Phase 1 不访问真实 Open-Meteo。
- Phase 2A 不写 Tablestore。
- Phase 2B 才允许读取真实凭证并写 Tablestore。
- Phase 3 前不得提交真实 credential CSV。
- 每个阶段都必须遵守 AGENTS.md 的项目边界和安全要求。

## 边界情况

- 如果 Phase 1 需要模拟 Open-Meteo 响应，应放入测试 fixture 或代码内安全样例，不包含真实 API 响应中的敏感信息。
- 如果后续发现 Open-Meteo 字段可用性与预期不同，应按分层降级策略处理，并在 Phase 2A 记录 live dry-run 结果。
- 如果 Tablestore SDK 接口与预期不一致，应在 Phase 2B 中封装适配层并补测试。

## 待人工确认的问题

无
