# 12 Acceptance Checklist

## 设计目标

列出人工审核和阶段验收清单，确保每个阶段都有明确完成标准。

## 具体方案

Phase 0 acceptance：

- `docs/design_review/` 下 14 个审核文档均已创建。
- 每个文件包含设计目标、具体方案、关键约束、边界情况、待人工确认的问题。
- 文档明确只做 PV 发电预测，不做储能、分时电价、负载预测或机器学习。

Phase 1 acceptance：

- `python -m pv_forecast run --config config/site.example.yaml --dry-run` 可执行。
- dry-run 输出 summary + 前 3 / 后 3 个预测点。
- dry-run 生成 96 个 PV forecast points。
- dry-run 使用 fixture/mock 天气数据，不访问真实 Open-Meteo。
- dry-run 不要求密钥、不连接 Tablestore、不写行。

Phase 2A acceptance：

- real Open-Meteo live dry-run 可执行。
- 能构造正式 Open-Meteo 请求参数并解析真实响应。
- 字段缺失时按 GTI instant -> GTI -> shortwave -> cloud cover -> clear-sky fallback 降级。
- 不连接 Tablestore、不加载真实凭证、不写行。

Phase 2B acceptance：

- 真实运行可加载环境变量或 CSV 凭证。
- `create_tables_if_not_exists=true` 时自动创建缺失表。
- 正常运行写入 1 行 raw、96 行 weather points、96 行 PV forecast。
- batch write 每批不超过 100 行。

Phase 3 acceptance：

- `pytest` 通过。
- `ruff check .` 通过。
- README 覆盖项目范围、限制、安装、配置、凭证、安全、Open-Meteo、Tablestore 和 troubleshooting。
- 无真实 AccessKey 泄露。

## 关键约束

- 验收不能依赖真实 Open-Meteo 或真实 Tablestore 的单元测试。
- 真实写入验收需要用户本地配置真实凭证，但不能在日志或文档中暴露。
- 所有预测点间隔必须为 15 分钟。
- 夜间预测必须为 0。
- 功率不得超过 inverter rated power。

## 边界情况

- 如果真实 Open-Meteo 失败，真实运行仍应生成 clear-sky fallback，并写入 raw error、fallback weather rows 和 PV forecast。
- fallback weather rows 不使用 `-999999`，缺失天气数值字段不写入。
- 如果真实 Tablestore 不可用，真实运行应失败并报告表名/行数，不泄露密钥。
- 如果用户只运行 dry-run，则不需要任何真实凭证或外部存储。

## 待人工确认的问题

无
