# 13 Risks And Assumptions

## 设计目标

记录当前需求中的风险、假设和需要人工拍板的点，避免后续编码阶段把隐含假设写死。

## 具体方案

主要假设：

- AGENTS.md 是基础约束，用户后续补充规则可在人工确认后覆盖冲突点。
- 当前站点只需要单站点 PV forecast。
- `panel_azimuth_compass_degree=0` 表示澳洲常规北向，不自动纠正。
- Open-Meteo 字段缺失时采用 AGENTS.md 的分层降级策略，而不是严格必要字段整体 fallback。
- hard required 字段只有 `time`，以及足够生成 96 个 15 分钟 `target_time`。
- Open-Meteo 完全失败时使用 clear-sky fallback。
- 不使用 `-999999` sentinel；缺失天气数值字段不写入。
- Phase 1 dry-run 优先用于本地验证流程，不用于验证真实 Open-Meteo 或 Tablestore 可用性。

## 关键约束

- 不引入超出 MVP 的业务范围。
- 不泄露 AccessKey。
- 不在测试中访问真实外部服务。
- 不自动删除、重建或破坏性迁移 Tablestore 表。
- 使用 IANA timezone 和 timezone-aware datetime。

## 边界情况

- Open-Meteo 官方变量支持可能随地区、模型和时间变化；字段缺失会触发分层降级，可能降低天气修正能力。
- 澳大利亚 15 分钟天气数据可能由 hourly 数据插值得到，README 必须说明该限制。
- Tablestore SDK 的建表参数和 reserved throughput 表达可能需要在 Phase 2B 结合 SDK 实际接口校正。
- fallback weather rows 会省略缺失天气数值字段，消费方必须识别 `raw_available=false`、`weather_data_status="fallback"` 和 `fallback_reason`。

## 待人工确认的问题

无
