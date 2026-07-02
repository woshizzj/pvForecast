# 04 Open-Meteo Integration

## 设计目标

定义 Open-Meteo Forecast API 的请求、解析和失败判定策略，为后续天气接入和 fallback 行为提供审核依据。

## 具体方案

请求 endpoint：

```text
https://api.open-meteo.com/v1/forecast
```

请求参数：

- `latitude`
- `longitude`
- `timezone`
- `forecast_minutely_15=96`
- `tilt={panel_tilt_degree}`
- `azimuth={open_meteo_azimuth_degree}`
- `minutely_15=temperature_2m,cloud_cover,shortwave_radiation,direct_radiation,direct_normal_irradiance,diffuse_radiation,global_tilted_irradiance,global_tilted_irradiance_instant,weather_code,is_day`

Open-Meteo azimuth 转换：

```python
open_meteo_azimuth = normalize_to_minus_180_180(
    panel_azimuth_compass_degree - 180
)
```

示例：

- compass `0` North -> Open-Meteo `-180` 或 `180`
- compass `90` East -> Open-Meteo `-90`
- compass `180` South -> Open-Meteo `0`
- compass `270` West -> Open-Meteo `90`

## 关键约束

- 采用 AGENTS.md 的分层降级策略，不采用“必要字段缺失即整体 fallback”的严格规则。
- hard required 字段只有 `time`，以及足够生成 96 个 15 分钟 `target_time`。
- weather factor 正式优先级为：`global_tilted_irradiance_instant` -> `global_tilted_irradiance` -> `shortwave_radiation` -> `cloud_cover` -> clear-sky fallback。
- `temperature_2m` 不作为 hard required；缺失时 `temperature_factor=1.0`。
- `is_day` 不作为 hard required；缺失时使用 pvlib `solar_elevation` 判断夜间，且不得把缺失当作夜间。
- `weather_code` 不作为 hard required；缺失不影响预测。
- 单元测试不得访问真实 Open-Meteo。
- Phase 0 不访问真实 Open-Meteo。
- Phase 1 dry-run 必须完全使用 fixture/mock，不访问真实 Open-Meteo。
- Phase 2A 才引入 real Open-Meteo live dry-run，但仍不写 Tablestore。

## 边界情况

- HTTP 非 2xx、超时、JSON 解析失败、缺少 `minutely_15`、缺少 `time`、目标时间不足 96 点，均视为 Open-Meteo 完全失败。
- 可选字段数组缺失或长度不足时，只影响该字段本身；解析器应按优先级寻找可用字段或降级。
- 如果 GTI、shortwave、cloud cover 都不可用，则 PV forecast 使用 clear-sky fallback。
- 如果 `temperature_2m` 缺失，温度修正不生效，`temperature_factor=1.0`。
- 如果 `is_day` 缺失，夜间判断依赖 pvlib `solar_elevation`。
- Open-Meteo 返回超过 96 点时，选择 forecast window 内前 96 个 15 分钟目标时间。

## 待人工确认的问题

无
