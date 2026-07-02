# 00 Requirements Confirmation

## 设计目标

确认 PV 发电预测 MVP 的开发边界、成功标准和 Phase 0 之后的推进顺序，确保后续编码只围绕单电站 PV 发电预测展开。

## 具体方案

- 本项目第一阶段只实现 PV generation forecasting。
- 单电站配置来自 `config/site.yaml`，示例配置来自 `config/site.example.yaml`。
- 当前开发站点坐标为 `latitude=-35.0847036`、`longitude=138.5910657`。
- 当 `timezone: "auto"` 时，使用经纬度自动识别 IANA timezone，当前站点预期为 `Australia/Adelaide`。
- 预测周期为未来 24 小时，预测粒度为 15 分钟，总计 96 个预测点。
- 使用 Open-Meteo 作为天气预报来源，使用 pvlib 生成 clear-sky baseline 和 POA irradiance。
- 输出最终写入阿里云 Tablestore 三张宽表：原始天气响应、解析天气点、PV 预测点。
- 程序在配置允许时自动检查并创建缺失的 Tablestore 表。
- Phase 0 只产出设计审核文档；Phase 1 实现 fixture/mock dry-run；Phase 2A 实现 real Open-Meteo live dry-run 且不写 Tablestore；Phase 2B 实现自动建表和真实写入；Phase 3 完成测试、README 和安全清理。

## 关键约束

- 不做储能充放电调度。
- 不做分时电价策略。
- 不做负载预测。
- 不做机器学习训练或模型 pipeline。
- 不做多站点管理。
- 不做 Web frontend。
- 不使用关系型数据库。
- 不将 AccessKey 写入源码、配置、README、测试、日志或异常详情。
- dry-run 不得要求密钥存在，不得连接 Tablestore，不得写入任何行。
- 单元测试不得访问真实 Open-Meteo 或真实 Tablestore。

## 边界情况

- 如果 Open-Meteo 部分天气字段缺失，按 AGENTS.md 的分层降级策略计算 weather factor：`global_tilted_irradiance_instant` -> `global_tilted_irradiance` -> `shortwave_radiation` -> `cloud_cover` -> clear-sky fallback。
- Open-Meteo hard required 字段只有 `time`，以及足够生成 96 个 15 分钟 `target_time`。
- 如果 Open-Meteo 完全失败，使用 clear-sky fallback 生成 96 个 PV 预测点，`weather_factor=1.0`、`temperature_factor=1.0`、`confidence_score=0.30`。
- 不使用 `-999999` sentinel；fallback weather points 可以写 96 行，缺失天气数值字段不写入，并写入 `raw_available=false`、`weather_data_status="fallback"`、`fallback_reason="open_meteo_request_failed"`。
- 如果 Tablestore 表已存在但主键不兼容，真实写入阶段应抛出清晰错误，不自动删除、重建或迁移表。
- 如果配置验证失败，应在 API 调用和 Tablestore 操作前停止。

## 待人工确认的问题

无
