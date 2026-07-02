# 08 Error Handling And Fallback

## 设计目标

定义配置、Open-Meteo、Tablestore 和凭证错误的处理方式，特别是 Open-Meteo 字段降级和完全失败时的 clear-sky fallback 策略。

## 具体方案

Open-Meteo 失败时：

- 不立即崩溃。
- 生成 96 个 clear-sky fallback PV forecast points。
- `confidence_score=0.30`。
- `weather_factor=1.0`。
- `temperature_factor=1.0`。
- 非 dry-run 且 Tablestore 可用时，写入 1 行 raw error record。
- 可以写入 96 行 `weather_openmeteo_points` fallback rows，缺失天气数值字段不写入。
- fallback weather rows 写入 `raw_available=false`、`weather_data_status="fallback"`、`fallback_reason="open_meteo_request_failed"`。

Open-Meteo 字段缺失但请求成功时：

- 按 `global_tilted_irradiance_instant` -> `global_tilted_irradiance` -> `shortwave_radiation` -> `cloud_cover` -> clear-sky fallback 的优先级计算 weather factor。
- `temperature_2m` 缺失时 `temperature_factor=1.0`。
- `is_day` 缺失时使用 pvlib `solar_elevation` 判断夜间。
- `weather_code` 缺失时不影响预测。

真实运行中 Tablestore 失败时：

- 抛出异常。
- 包含表名和尝试写入行数。
- 不包含 endpoint 之外的敏感信息，不包含 AccessKey。

配置失败时：

- 抛出清晰验证错误。
- 包含缺失字段名。
- 不继续 API 调用或写入。

## 关键约束

- 不使用 `-999999` sentinel。
- 缺失天气数值字段应不写入，预测服务通过字段缺失和 `raw_available/weather_data_status` 判断数据状态。
- 不泄露密钥。
- dry-run 不因凭证缺失失败。
- Open-Meteo 分层降级策略以 AGENTS.md 和用户最新确认为准。

## 边界情况

- `is_day` 缺失不能等同于夜间；fallback 时应由 solar elevation 和 clear-sky 规则决定是否为 0。
- `weather_code` 缺失仅表示天气状态未知，不影响预测。
- 如果 Open-Meteo 返回部分可选字段数组长度不一致，应忽略该字段或按缺失处理；如果 `time` 不足 96 个目标点，则视为完全失败。
- 如果 Tablestore 写 raw error record 也失败，真实运行应报告 Tablestore failure。

## 待人工确认的问题

无
