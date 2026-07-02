# 10 Test Plan

## 设计目标

规划不访问真实外部服务的测试体系，覆盖配置、时区、Open-Meteo 解析、算法、dry-run、Tablestore 行构造和 fallback。

## 具体方案

测试类型：

- Unit tests for config loading and validation.
- Unit tests for timezone auto detection.
- Unit tests for compass azimuth to Open-Meteo azimuth conversion.
- Unit tests for fake CSV credential loading.
- Unit tests for Open-Meteo response parsing using fixtures.
- Unit tests for PV baseline and forecast boundary rules.
- Unit tests for Tablestore row builders and primary key order.
- CLI tests for dry-run no credentials and no Tablestore writes.
- Fallback tests for Open-Meteo failure, fallback weather rows, and omitted missing numeric fields.
- Degradation tests for GTI instant -> GTI -> shortwave -> cloud cover -> clear-sky fallback.
- Tests for missing `temperature_2m`, missing `is_day`, and missing `weather_code`.

Required commands:

```bash
pytest
ruff check .
```

## 关键约束

- 单元测试不得访问真实 Open-Meteo。
- 单元测试不得访问真实 Tablestore。
- 单元测试不得读取真实 `config/secrets/aliyun_tablestore_credentials.csv`。
- 测试凭证只能使用临时 fake CSV。
- dry-run 测试必须断言不加载真实凭证、不初始化 Tablestore client、不写行。
- Phase 1 dry-run 必须完全使用 fixture/mock，不访问真实 Open-Meteo。
- 测试中不得包含真实 AccessKey 值。

## 边界情况

- 夜间 `forecast_power_kw` 必须为 0。
- `forecast_power_kw` 不得超过 `inverter_rated_power_kw`。
- 预测点数量必须为 96。
- `target_time` 间隔必须为 15 分钟。
- Open-Meteo 失败时仍生成 96 个 PV forecast points。
- Open-Meteo 完全失败时 fallback weather rows 不写缺失天气数值字段，并包含 `raw_available=false`、`weather_data_status="fallback"`、`fallback_reason="open_meteo_request_failed"`。
- `temperature_2m` 缺失时 `temperature_factor=1.0`。
- `is_day` 缺失时不按夜间处理，应使用 solar elevation 判断。
- `weather_code` 缺失不影响预测。
- 自动建表启用时，应调用 `ensure_tables`；dry-run 不调用。

## 待人工确认的问题

无
