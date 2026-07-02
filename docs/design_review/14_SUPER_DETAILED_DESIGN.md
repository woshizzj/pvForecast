# 14 超级详细设计文档

## 1. 文档目的

本文档是 Phase 0.5 设计总文档，用于把 `AGENTS.md` 以及 `docs/design_review/00` 到 `13` 的审核结论合并成一份可执行的开发规格。

本阶段只产出设计文档，不写业务代码，不创建 Python package，不访问真实 Open-Meteo，不连接 Alibaba Cloud Tablestore，不读取真实 credential CSV，不自动建表，不写入任何真实数据。

本文档的目标是让开发者仅凭此文档，就能理解并实现：

- Phase 1: fixture/mock dry-run。
- Phase 2A: real Open-Meteo live dry-run，不写 Tablestore。
- Phase 2B: 自动建表 + Tablestore 写入。
- Phase 3: tests、README、安全清理。

## 2. 项目范围

本 MVP 只做单电站 PV 发电预测。

明确在范围内：

- 从 `config/site.yaml` 读取单个 PV site 配置。
- `timezone: "auto"` 时通过经纬度自动识别 IANA timezone。
- 当前站点坐标 `latitude=-35.0847036`、`longitude=138.5910657`，预期 timezone 为 `Australia/Adelaide`。
- 未来 24 小时 PV 发电预测。
- 15 分钟预测粒度。
- 每次运行生成 96 个 PV forecast points。
- Open-Meteo 天气接入和字段降级。
- pvlib clear-sky baseline。
- dry-run 摘要输出。
- Alibaba Cloud Tablestore 三张宽表写入。
- 自动建表。
- pytest 和 ruff。

明确不做：

- 不做储能调度。
- 不做分时电价策略。
- 不做 Flatpeak tariff integration。
- 不做负载预测。
- 不做机器学习训练。
- 不做历史 PV 修正。
- 不做多电站管理。
- 不做 Web frontend。
- 不使用关系型数据库。
- 不做生产级收益计算。

## 3. 需求追踪矩阵

| 需求项 | 来源文档 | 设计落点 | 实现阶段 | 验收方式 |
| --- | --- | --- | --- | --- |
| 单电站配置 | `AGENTS.md`, `03_CONFIG_SPEC.md` | `site` 嵌套 YAML + `SiteConfig` | Phase 1 | config 单测加载 `site_id="1"` |
| `timezone="auto"` | `AGENTS.md`, `09_TIMEZONE_AND_TIME_WINDOW.md` | `TimezoneResolver` 使用 `timezonefinder` | Phase 1 | timezone 单测 |
| `Australia/Adelaide` | `AGENTS.md` | 当前坐标自动解析预期值 | Phase 1 | `timezone auto -> Australia/Adelaide` |
| 24 小时预测 | `AGENTS.md` | `ForecastConfig.horizon_hours=24` | Phase 1 | 96 点、15 分钟间隔 |
| 15 分钟粒度 | `AGENTS.md` | `interval_minutes=15` | Phase 1 | time window 单测 |
| 96 个预测点 | `AGENTS.md` | `TimeWindowGenerator` 输出 96 target times | Phase 1 | forecast count 单测 |
| Open-Meteo fixture/mock dry-run | `11_IMPLEMENTATION_PLAN.md` | `FixtureWeatherProvider` | Phase 1 | dry-run 不联网 |
| real Open-Meteo live dry-run | `11_IMPLEMENTATION_PLAN.md` | `OpenMeteoClient` + `--live-weather --dry-run` | Phase 2A | live dry-run 命令 |
| Open-Meteo 分层降级 | `04_OPEN_METEO_INTEGRATION.md` | `WeatherParser` + `PVForecastService` | Phase 1/2A | 降级路径单测 |
| clear-sky fallback | `08_ERROR_HANDLING_AND_FALLBACK.md` | `forecast_mode="clear_sky_fallback"` | Phase 1/2A/2B | failure fixture 单测 |
| 不使用 `-999999` | `08_ERROR_HANDLING_AND_FALLBACK.md` | 缺失天气数值字段不写入 | Phase 1/2B | row builder 单测 |
| Tablestore 三张表 | `06_TABLESTORE_SCHEMA.md` | raw、weather points、pv forecast | Phase 2B | row builder + fake client |
| 自动建表 | `06_TABLESTORE_SCHEMA.md` | `TablestoreSchemaManager.ensure_tables` | Phase 2B | ensure tables 单测 |
| dry-run 不读取密钥 | `07_CREDENTIALS_SECURITY.md` | dry-run 不初始化 credentials loader | Phase 1 | CLI 单测 |
| dry-run 不连接 Tablestore | `12_ACCEPTANCE_CHECKLIST.md` | dry-run 不创建 Tablestore client | Phase 1 | mock 断言 |
| pytest | `AGENTS.md`, `10_TEST_PLAN.md` | `tests/` | Phase 1+ | `pytest` |
| ruff check | `AGENTS.md`, `10_TEST_PLAN.md` | `pyproject.toml` ruff 配置 | Phase 1+ | `ruff check .` |

## 4. 阶段边界

### Phase 1: fixture/mock dry-run

允许做：

- 创建 Python 项目骨架。
- 创建 `pyproject.toml`、`.gitignore`、`.env.example`、`config/site.example.yaml`。
- 实现配置加载、timezone 解析、方位角转换、时间窗口生成。
- 实现 Weather Provider Interface。
- 实现 `FixtureWeatherProvider`。
- 可以实现 `OpenMeteoClient` 接口和请求参数构造，但验收路径不得真实联网。
- 实现 weather parser、clear-sky calculator、PV forecast service。
- 实现 dry-run CLI 和摘要输出。
- 编写 pytest 和 ruff 配置。

禁止做：

- 禁止访问真实 Open-Meteo。
- 禁止连接 Tablestore。
- 禁止读取真实 credential CSV。
- 禁止写入任何真实数据。
- 禁止创建真实表。

输入：

- `config/site.example.yaml`。
- fixture/mock Open-Meteo-like weather payload。

输出：

- dry-run summary。
- 96 个内存中的 `ForecastPoint`。
- first 3 / last 3 forecast points。

验收标准：

- `python -m pv_forecast run --config config/site.example.yaml --dry-run` 可执行。
- 输出 96 点。
- 不联网、不读密钥、不连接 Tablestore。
- timezone 为 `Australia/Adelaide`。
- 夜间功率为 0。
- 功率不超过 10 kW。
- `pytest` 和 `ruff check .` 通过。

### Phase 2A: real Open-Meteo live dry-run

允许做：

- 实现真实 `OpenMeteoClient` HTTP 请求。
- 通过 `--live-weather --dry-run` 访问真实 Open-Meteo。
- 验证请求参数、字段解析、字段降级、fallback。
- 输出 dry-run summary。

禁止做：

- 禁止连接 Tablestore。
- 禁止读取真实 credential CSV。
- 禁止写入任何真实数据。

输入：

- `config/site.yaml` 或 `config/site.example.yaml`。
- Open-Meteo live response。

输出：

- live dry-run summary。
- 96 个 forecast points。
- Open-Meteo 请求成功/失败摘要。

验收标准：

- `python -m pv_forecast run --config config/site.yaml --live-weather --dry-run` 可执行。
- 不写库、不读密钥。
- 字段缺失时按优先级降级。

### Phase 2B: 自动建表 + Tablestore 写入

允许做：

- 读取环境变量或 `config/secrets/aliyun_tablestore_credentials.csv`。
- 初始化 Tablestore client。
- 检查并创建缺失表。
- 校验已存在表主键 schema。
- 批量写入 raw weather、weather points、PV forecast。

禁止做：

- 禁止提交真实 credential CSV。
- 禁止日志输出 AccessKey。
- 禁止 delete table。
- 禁止 drop table。
- 禁止自动重建已有表。
- 禁止破坏性迁移。

输入：

- `config/site.yaml`。
- 真实 Open-Meteo response 或 clear-sky fallback。
- 真实 Tablestore 凭证。

输出：

- 1 行 `weather_openmeteo_raw`。
- 96 行 `weather_openmeteo_points`。
- 96 行 `pv_forecast`。

验收标准：

- 表不存在时自动创建。
- 表存在且 schema 兼容时跳过创建。
- 表主键 schema 不兼容时报错。
- batch write 每批不超过 100 行。

### Phase 3: tests、README、安全清理

允许做：

- 完善单元测试和 CLI 测试。
- 完善 README。
- 完善 `.env.example`、`config/secrets/README.md`。
- 检查 `.gitignore`。
- 检查仓库中没有真实密钥。

禁止做：

- 禁止把 AccessKey 写入 README、测试、fixture、日志或异常。
- 禁止引入出范围业务能力。

输入：

- Phase 1/2A/2B 代码。

输出：

- 完整测试结果。
- README。
- 安全检查结论。

验收标准：

- `pytest` 通过。
- `ruff check .` 通过。
- README 包含 AGENTS.md 要求章节。
- 无真实密钥泄露。

## 5. 总体架构

```mermaid
flowchart TD
    CLI["CLI: python -m pv_forecast run"] --> ConfigLoader["Config Loader"]
    ConfigLoader --> TimezoneResolver["Timezone Resolver"]
    TimezoneResolver --> TimeWindowGenerator["Time Window Generator"]
    TimeWindowGenerator --> WeatherProvider["Weather Provider Interface"]
    WeatherProvider --> FixtureProvider["Fixture Weather Provider"]
    WeatherProvider --> OpenMeteoClient["OpenMeteoClient"]
    FixtureProvider --> WeatherParser["Weather Parser"]
    OpenMeteoClient --> WeatherParser
    TimeWindowGenerator --> ClearSkyCalculator["ClearSkyCalculator"]
    WeatherParser --> PVForecastService["PVForecastService"]
    ClearSkyCalculator --> PVForecastService
    PVForecastService --> DryRunReporter["DryRunReporter"]
    PVForecastService --> TablestoreWriter["TablestoreWriter"]
    TablestoreWriter --> TablestoreSchemaManager["TablestoreSchemaManager"]
```

Phase 1 真实实现：

- CLI。
- Config Loader。
- Timezone Resolver。
- Time Window Generator。
- Weather Provider Interface。
- Fixture Weather Provider。
- Weather Parser。
- ClearSkyCalculator。
- PVForecastService。
- DryRunReporter。

Phase 1 只做接口或轻量实现：

- OpenMeteoClient: 可实现请求参数构造和接口形状，但不在验收路径中真实联网。
- TablestoreSchemaManager: 不实现或只保留接口草案。
- TablestoreWriter: 不实现真实写入。

Phase 2A 扩展：

- OpenMeteoClient 真实 HTTP。

Phase 2B 扩展：

- TablestoreSchemaManager。
- TablestoreWriter。
- Credentials loader。

## 6. 数据流设计

### Phase 1 dry-run 数据流

```text
CLI --dry-run
  -> load config/site.example.yaml
  -> resolve timezone
  -> generate issue_time, forecast_start, 96 target_time
  -> FixtureWeatherProvider returns fixture minutely_15-like data
  -> WeatherParser builds WeatherPoint list
  -> ClearSkyCalculator computes solar/clear-sky/POA
  -> PVForecastService generates 96 ForecastPoint
  -> DryRunReporter prints summary + first 3 + last 3
```

失败行为：

- fixture 数据无效时抛出 `WeatherParsingError` 或进入预定义 fallback fixture。
- dry-run 不读取凭证，不初始化 Tablestore client。

### Phase 2A real Open-Meteo live dry-run 数据流

```text
CLI --live-weather --dry-run
  -> load config
  -> resolve timezone
  -> generate forecast window
  -> OpenMeteoClient fetches live response
  -> WeatherParser parses and degrades missing fields
  -> PVForecastService generates forecast
  -> DryRunReporter prints summary
```

失败行为：

- Open-Meteo HTTP/JSON/time failure -> clear-sky fallback。
- 仍不读取凭证，不连接 Tablestore。

### Phase 2B real write 数据流

```text
CLI without --dry-run
  -> load config
  -> load credentials
  -> fetch Open-Meteo live response
  -> parse weather or fallback
  -> generate forecast
  -> ensure Tablestore tables
  -> batch write raw, weather points, pv forecast
```

失败行为：

- Open-Meteo 失败允许 fallback。
- Tablestore 失败不 fallback，抛出异常。
- Credential 失败不 fallback，真实运行失败。

### Open-Meteo 完全失败 fallback 数据流

```text
OpenMeteoError
  -> build raw error record
  -> generate 96 target times from local window
  -> build fallback weather rows
  -> run clear-sky PV forecast
  -> dry-run print or Phase 2B write
```

fallback 行为：

- `forecast_mode="clear_sky_fallback"`。
- `weather_factor=1.0`。
- `temperature_factor=1.0`。
- `confidence_score=0.30`。
- fallback weather rows 写 `raw_available=false`、`weather_data_status="fallback"`、`fallback_reason="open_meteo_request_failed"`。
- 缺失天气数值字段不写入。
- 不使用 `-999999`。

### Open-Meteo 部分字段缺失降级数据流

```text
Open-Meteo success
  -> time exists and enough target times
  -> for each point:
       use GTI instant if available
       else use GTI
       else use shortwave_radiation
       else use cloud_cover
       else clear-sky fallback for weather factor
```

字段行为：

- `temperature_2m` 缺失：`temperature_factor=1.0`。
- `is_day` 缺失：用 pvlib `solar_elevation` 判断夜间。
- `weather_code` 缺失：不影响预测。

## 7. 项目目录设计

```text
pvForecast/
  AGENTS.md
  README.md
  pyproject.toml
  .env.example
  .gitignore
  config/
    site.example.yaml
    site.yaml
    secrets/
      .gitkeep
      README.md
      aliyun_tablestore_credentials.csv
  pv_forecast/
    __init__.py
    __main__.py
    cli.py
    config.py
    logging_config.py
    clients/
      __init__.py
      open_meteo_client.py
      tablestore_client.py
    models/
      __init__.py
      site_config.py
      weather.py
      forecast.py
      run.py
    services/
      __init__.py
      weather_ingestion_service.py
      pv_forecast_service.py
      tablestore_writer.py
    algorithms/
      __init__.py
      clearsky.py
      pv_baseline.py
    utils/
      __init__.py
      credentials.py
      time_utils.py
      solar_geometry.py
      json_utils.py
  tests/
    fixtures/
      open_meteo_success.json
      open_meteo_missing_gti_instant.json
      open_meteo_missing_gti.json
      open_meteo_missing_shortwave.json
      open_meteo_failure.json
    test_config.py
    test_credentials.py
    test_time_utils.py
    test_solar_geometry.py
    test_open_meteo_client.py
    test_weather_parser.py
    test_pv_baseline.py
    test_forecast_service.py
    test_tablestore_writer.py
    test_cli.py
  docs/
    design_review/
      00_REQUIREMENTS_CONFIRMATION.md
      ...
      14_SUPER_DETAILED_DESIGN.md
```

职责说明：

- `cli.py`: 参数解析、运行模式选择、错误出口。
- `config.py`: YAML 读取和 pydantic validation。
- `logging_config.py`: 安全日志配置。
- `open_meteo_client.py`: 请求参数构造和 Phase 2A live HTTP。
- `tablestore_client.py`: Phase 2B SDK wrapper。
- `site_config.py`: site/tablestore/open-meteo 配置模型。
- `weather.py`: weather point、raw record、parser 相关模型。
- `forecast.py`: forecast point 模型。
- `run.py`: run summary 模型。
- `weather_ingestion_service.py`: weather provider 选择和解析。
- `pv_forecast_service.py`: PV forecast 主流程。
- `tablestore_writer.py`: row builder、batch writer、schema manager。
- `clearsky.py`: pvlib clear-sky、solar position、POA。
- `pv_baseline.py`: clear-sky power baseline。
- `credentials.py`: Phase 2B credentials loader。
- `time_utils.py`: timezone-aware datetime、ceil to quarter、epoch ms。
- `solar_geometry.py`: azimuth conversion、solar elevation helpers。
- `json_utils.py`: stable JSON dump、SHA-256。

真实 `config/secrets/aliyun_tablestore_credentials.csv` 不得提交。`config/secrets/` 必须被 `.gitignore` 忽略，仅保留 `.gitkeep` 和 `README.md`。

## 8. 配置文件设计

`config/site.example.yaml` 完整结构：

```yaml
site:
  site_id: "1"
  timezone: "auto"
  latitude: -35.0847036
  longitude: 138.5910657
  pv_capacity_kwp: 10.0
  inverter_rated_power_kw: 10.0
  panel_tilt_degree: 25.0
  panel_azimuth_compass_degree: 0.0
  system_derate_factor: 0.88
  site_factor: 1.0

forecast:
  horizon_hours: 24
  interval_minutes: 15
  point_count: 96
  model_version: "pv-clearsky-openmeteo-v1"

open_meteo:
  endpoint: "https://api.open-meteo.com/v1/forecast"
  provider: "open-meteo"
  request_timeout_seconds: 20
  max_attempts: 3

tablestore:
  endpoint: "https://pvForecast.cn-shanghai.ots.aliyuncs.com"
  instance_name: "pvForecast"
  credentials_csv_path: "config/secrets/aliyun_tablestore_credentials.csv"
  create_tables_if_not_exists: true
```

说明：

- `site` 必须存在。
- `forecast` 可有默认值，但建议在 example 中显式写出，便于审查。
- `open_meteo` 可有默认值。
- `tablestore` 在 dry-run 中不需要使用；真实运行必须有效。
- `panel_azimuth_compass_degree=0` 表示指南针北向，对澳洲住宅 PV 是合理默认。
- 不允许在 YAML 中写 AccessKey ID 或 AccessKey Secret。

## 9. 密钥处理设计

Phase 1：

- 不读取真实密钥。
- 不读取 `config/secrets/aliyun_tablestore_credentials.csv`。
- 不初始化 credential loader。
- 不连接 Tablestore。

Phase 2A：

- live weather dry-run 仍不读取真实密钥。
- 不连接 Tablestore。

Phase 2B：

- 才允许读取密钥。
- 优先环境变量：
  - `TABLESTORE_ACCESS_KEY_ID`
  - `TABLESTORE_ACCESS_KEY_SECRET`
- 其次 CSV：
  - `config/secrets/aliyun_tablestore_credentials.csv`

CSV header 兼容：

- `AccessKey ID`, `AccessKey Secret`
- `AccessKeyId`, `AccessKeySecret`
- `access_key_id`, `access_key_secret`

CSV parser 要兼容：

- UTF-8 BOM。
- leading/trailing spaces。
- 大小写差异。
- 下划线或空格差异。

禁止：

- 不得把 AccessKey 写入源码。
- 不得把 AccessKey 写入配置。
- 不得把 AccessKey 写入 README。
- 不得把 AccessKey 写入测试或 fixture。
- 不得把 AccessKey 写入日志或异常。
- 不得打印完整环境变量。

`.gitignore` 必须包含：

```gitignore
.env
config/secrets/*
!config/secrets/.gitkeep
!config/secrets/README.md
*.key
*.pem
```

## 10. 时间与时区设计

timezone：

- `timezone="auto"` 使用 `timezonefinder`。
- 当前坐标 `-35.0847036, 138.5910657` 预期识别为 `Australia/Adelaide`。
- 如果配置写具体 IANA timezone，直接使用并验证。
- 不硬编码 UTC offset。
- 全链路使用 timezone-aware datetime。

issue time：

- `forecast_issue_time` 在程序运行开始时生成。
- 使用 resolved timezone 表示本地 ISO。
- 同时存储 UTC epoch milliseconds。

forecast start：

- 将 `forecast_issue_time` 向上取整到下一个 15 分钟边界。
- 如果刚好在 15 分钟边界，可使用当前边界作为 start。

伪代码：

```python
def ceil_to_next_interval(dt, interval_minutes=15):
    # dt must be timezone-aware
    discard = timedelta(
        minutes=dt.minute % interval_minutes,
        seconds=dt.second,
        microseconds=dt.microsecond,
    )
    if discard == timedelta(0):
        return dt
    return dt + (timedelta(minutes=interval_minutes) - discard)
```

target times：

- 从 `forecast_start` 开始生成 96 个点。
- 每个点间隔 15 分钟。
- `forecast_end` 可定义为最后一个 target time，或展示时定义为 `forecast_start + 24h`。dry-run 输出建议同时展示 first target 和 coverage end。

存储：

- `target_time_iso`: resolved timezone 下 ISO 字符串。
- `target_ts_ms`: UTC epoch milliseconds。
- `horizon_minutes`: 以原始 `forecast_issue_time` 为基准计算 `target_time - forecast_issue_time`，四舍五入或截断为整数分钟；建议使用整数 floor/round 前在测试中固定。

`target_index`：

- 建议加入内存模型和 dry-run 输出辅助调试，范围 `0..95`。
- 不作为 AGENTS.md 已定义的 Tablestore 主键。
- 可作为非主键属性保留到后续扩展，但 Phase 2B 默认不写入，除非再次审核确认。

## 11. Open-Meteo 接入设计

endpoint：

```text
https://api.open-meteo.com/v1/forecast
```

请求参数：

- `latitude={site.latitude}`
- `longitude={site.longitude}`
- `timezone={resolved_timezone}`
- `forecast_minutely_15=96`
- `tilt={panel_tilt_degree}`
- `azimuth={open_meteo_azimuth_degree}`
- `minutely_15=temperature_2m,cloud_cover,shortwave_radiation,direct_radiation,direct_normal_irradiance,diffuse_radiation,global_tilted_irradiance,global_tilted_irradiance_instant,weather_code,is_day`

Phase 1：

- 不真实联网。
- `OpenMeteoClient` 可以只实现 `build_request_params()`。
- Weather data 来自 `FixtureWeatherProvider`。

Phase 2A：

- 才真实联网。
- 使用 `httpx`。
- 使用 `tenacity` 做网络层重试。
- 如果 Open-Meteo 拒绝某个可选变量，可按 AGENTS.md 尝试减少变量后重试；最终无法得到足够 `time` 点时进入 clear-sky fallback。

Phase 2B：

- 真实运行默认使用 live Open-Meteo。
- 请求参数 JSON 写入 raw record 的 `request_params_json`。

Open-Meteo azimuth 转换：

config compass：

- `0=North`
- `90=East`
- `180=South`
- `270=West`

Open-Meteo：

- `0=South`
- `-90=East`
- `90=West`
- `±180=North`

转换：

```python
open_meteo_azimuth = normalize_to_minus_180_180(
    panel_azimuth_compass_degree - 180
)
```

测试样例：

- compass `0` -> Open-Meteo `-180` 或 `180`。
- compass `90` -> Open-Meteo `-90`。
- compass `180` -> Open-Meteo `0`。
- compass `270` -> Open-Meteo `90`。

## 12. Open-Meteo 字段解析和降级设计

hard required：

- `time`。
- 足够生成 96 个 15 分钟 `target_time`。

不是 hard required：

- `temperature_2m`。
- `is_day`。
- `weather_code`。
- GTI、shortwave、cloud cover 等天气修正字段。

weather factor 优先级：

```text
global_tilted_irradiance_instant
-> global_tilted_irradiance
-> shortwave_radiation
-> cloud_cover
-> clear-sky fallback
```

字段缺失规则：

- `temperature_2m` 缺失：`temperature_factor=1.0`。
- `is_day` 缺失：用 pvlib `solar_elevation` 判断夜间，不得把缺失当作夜间。
- `weather_code` 缺失：不影响预测。
- 天气数值字段缺失：不写入该属性，不使用占位数。
- 不使用 `-999999` sentinel。

解析输入：

- Open-Meteo JSON response。
- forecast window。
- resolved timezone。

解析输出：

- 96 个 `WeatherPoint`。
- `OpenMeteoRawRecord`。
- `weather_data_status`：
  - `"open_meteo"`: 真实或 fixture Open-Meteo-like 数据可用。
  - `"fallback"`: Open-Meteo 完全失败。
  - `"partial"`: 请求成功但部分天气字段缺失，仍可分层降级。

失败行为：

- HTTP 非 2xx、超时、JSON 解析失败、缺少 `minutely_15`、缺少 `time`、可用 target time 少于 96 个：Open-Meteo 完全失败。
- 单个可选字段缺失或长度不足：只将该字段视为缺失。

## 13. clear-sky / pvlib 设计

使用 pvlib 计算：

- solar position。
- clear-sky irradiance。
- POA irradiance。
- clear-sky PV power baseline。

输入：

- 96 个 timezone-aware target times。
- latitude。
- longitude。
- panel tilt。
- panel azimuth compass degree。
- pv capacity。

输出：

- `solar_elevation`。
- `clear_sky_ghi`。
- `clear_sky_poa_wm2`。
- `clear_sky_power_kw`。

公式：

```text
clear_sky_power_kw = pv_capacity_kwp * clear_sky_poa_wm2 / 1000
```

边界：

- `clear_sky_poa_wm2 <= 0` 时预测为 0。
- `solar_elevation <= 0` 时预测为 0。
- pvlib 时间输入必须 timezone-aware。

注意：

- MVP 不做 module temperature modeling。
- MVP 不做历史发电校正。
- MVP 使用 air temperature approximation。

## 14. PV 预测算法设计

核心公式：

```text
forecast_power_kw =
  clear_sky_power_kw
  * weather_factor
  * temperature_factor
  * system_derate_factor
  * site_factor
```

能量公式：

```text
forecast_energy_kwh = forecast_power_kw * interval_minutes / 60
```

weather factor：

```text
if GTI instant exists and clear_sky_poa_wm2 > 0:
    weather_factor = clamp(GTI_instant / clear_sky_poa_wm2, 0.0, 1.10)
elif GTI exists and clear_sky_poa_wm2 > 0:
    weather_factor = clamp(GTI / clear_sky_poa_wm2, 0.0, 1.10)
elif shortwave_radiation exists and clear_sky_ghi > 0:
    weather_factor = clamp(shortwave_radiation / clear_sky_ghi, 0.0, 1.10)
elif cloud_cover exists:
    weather_factor = clamp(1 - 0.75 * cloud_cover / 100, 0.05, 1.0)
else:
    weather_factor = 1.0
```

temperature factor：

```text
if temperature_2m_c exists:
    temperature_factor = 1 - 0.004 * max(0, temperature_2m_c - 25)
    temperature_factor = clamp(temperature_factor, 0.85, 1.05)
else:
    temperature_factor = 1.0
```

边界：

- 功率下限为 0。
- 功率上限为 `inverter_rated_power_kw`。
- inverter 缺失时用 `pv_capacity_kwp`。
- 夜间为 0。
- `is_day == 0` 时为 0。
- `is_day` 缺失时不用它判断夜间，而用 `solar_elevation`。
- `weather_code` 不参与核心计算。

## 15. confidence_score 设计

规则：

- `0.90`: 使用 `global_tilted_irradiance_instant` 或 `global_tilted_irradiance`，且 `temperature_2m` 和 `is_day` 可用。
- `0.75`: 使用 GTI 但 `temperature_2m` 或 `is_day` 缺失，或使用 `shortwave_radiation`。
- `0.60`: 使用 `cloud_cover`。
- `0.30`: Open-Meteo 完全失败，或无任何天气修正字段，只能 clear-sky fallback。

说明：

- confidence 是规则型质量分，不是统计置信区间。
- 单个点可按该点可用字段计算 confidence。
- dry-run summary 可展示平均 confidence 或最小 confidence；Phase 1 建议只展示 forecast mode 和点级 confidence。

## 16. fallback 设计

Open-Meteo 完全失败时：

- 仍生成 96 个 PV forecast points。
- `weather_factor=1.0`。
- `temperature_factor=1.0`。
- `confidence_score=0.30`。
- `forecast_mode="clear_sky_fallback"`。
- 非 dry-run 且 Tablestore 可用时写 raw error record。
- fallback weather rows 可以写 96 行。
- fallback weather rows 写 `raw_available=false`。
- `weather_data_status="fallback"`。
- `fallback_reason="open_meteo_request_failed"`。
- 缺失天气数值字段不写入。
- 不使用 `-999999`。

Open-Meteo 部分字段缺失时：

- 不算完全失败。
- `weather_data_status="partial"`。
- 按字段优先级降级。
- 只有无任何天气修正字段时，点级 weather factor 走 clear-sky fallback。

## 17. 数据模型设计

### SiteConfig

| 字段名 | 类型 | 必需 | 默认值 | 说明 |
| --- | --- | --- | --- | --- |
| `site_id` | `str` | 是 | 无 | 单电站 ID |
| `timezone` | `str` | 是 | `"auto"` | `"auto"` 或 IANA timezone |
| `latitude` | `float` | 是 | 无 | 纬度 |
| `longitude` | `float` | 是 | 无 | 经度 |
| `pv_capacity_kwp` | `float` | 是 | 无 | 组件容量 |
| `inverter_rated_power_kw` | `float | None` | 否 | `None` | 逆变器额定功率 |
| `panel_tilt_degree` | `float` | 是 | 无 | 组件倾角 |
| `panel_azimuth_compass_degree` | `float` | 是 | 无 | 指南针方位角 |
| `system_derate_factor` | `float` | 是 | `0.88` | 系统折减 |
| `site_factor` | `float` | 是 | `1.0` | 站点校正因子 |
| `resolved_timezone` | `str | None` | 否 | `None` | 运行时解析结果 |

### ForecastConfig

| 字段名 | 类型 | 必需 | 默认值 | 说明 |
| --- | --- | --- | --- | --- |
| `horizon_hours` | `int` | 否 | `24` | 预测周期 |
| `interval_minutes` | `int` | 否 | `15` | 预测粒度 |
| `point_count` | `int` | 否 | `96` | 点数 |
| `model_version` | `str` | 否 | `"pv-clearsky-openmeteo-v1"` | 模型版本 |

### OpenMeteoConfig

| 字段名 | 类型 | 必需 | 默认值 | 说明 |
| --- | --- | --- | --- | --- |
| `endpoint` | `str` | 否 | Open-Meteo Forecast URL | API endpoint |
| `provider` | `str` | 否 | `"open-meteo"` | provider name |
| `request_timeout_seconds` | `float` | 否 | `20` | HTTP timeout |
| `max_attempts` | `int` | 否 | `3` | 网络重试次数 |
| `minutely_15_variables` | `list[str]` | 否 | 设计变量列表 | 请求字段 |

### TablestoreConfig

| 字段名 | 类型 | 必需 | 默认值 | 说明 |
| --- | --- | --- | --- | --- |
| `endpoint` | `str` | 真实运行是 | 无 | Tablestore endpoint |
| `instance_name` | `str` | 真实运行是 | 无 | instance |
| `credentials_csv_path` | `str` | 否 | `config/secrets/aliyun_tablestore_credentials.csv` | CSV 路径 |
| `create_tables_if_not_exists` | `bool` | 否 | `true` | 自动建表 |

### WeatherPoint

| 字段名 | 类型 | 必需 | 默认值 | 说明 |
| --- | --- | --- | --- | --- |
| `target_index` | `int` | 是 | 无 | 0 到 95，内存辅助 |
| `target_time` | `datetime` | 是 | 无 | timezone-aware |
| `target_ts_ms` | `int` | 是 | 无 | UTC epoch ms |
| `temperature_2m_c` | `float | None` | 否 | `None` | 缺失则不做温度修正 |
| `cloud_cover_percent` | `float | None` | 否 | `None` | cloud fallback |
| `shortwave_radiation_wm2` | `float | None` | 否 | `None` | GHI fallback |
| `direct_radiation_wm2` | `float | None` | 否 | `None` | 存储字段 |
| `direct_normal_irradiance_wm2` | `float | None` | 否 | `None` | 存储字段 |
| `diffuse_radiation_wm2` | `float | None` | 否 | `None` | 存储字段 |
| `global_tilted_irradiance_wm2` | `float | None` | 否 | `None` | GTI |
| `global_tilted_irradiance_instant_wm2` | `float | None` | 否 | `None` | GTI instant |
| `weather_code` | `int | None` | 否 | `None` | 缺失不影响预测 |
| `is_day` | `int | None` | 否 | `None` | 缺失用 solar elevation |
| `raw_available` | `bool` | 是 | `true` | 原始天气是否可用 |
| `weather_data_status` | `str` | 是 | `"open_meteo"` | open_meteo/partial/fallback |
| `fallback_reason` | `str | None` | 否 | `None` | fallback 原因 |

### ForecastPoint

| 字段名 | 类型 | 必需 | 默认值 | 说明 |
| --- | --- | --- | --- | --- |
| `target_index` | `int` | 是 | 无 | 0 到 95 |
| `target_time` | `datetime` | 是 | 无 | timezone-aware |
| `target_ts_ms` | `int` | 是 | 无 | UTC epoch ms |
| `horizon_minutes` | `int` | 是 | 无 | 相对 issue time |
| `forecast_power_kw` | `float` | 是 | 无 | 预测功率 |
| `forecast_energy_kwh` | `float` | 是 | 无 | 15 分钟电量 |
| `clear_sky_power_kw` | `float` | 是 | 无 | clear-sky baseline |
| `clear_sky_poa_wm2` | `float` | 是 | 无 | POA |
| `weather_adjusted_poa_wm2` | `float` | 是 | 无 | 天气修正后 POA |
| `weather_factor` | `float` | 是 | 无 | 天气因子 |
| `temperature_factor` | `float` | 是 | 无 | 温度因子 |
| `solar_elevation` | `float` | 是 | 无 | 太阳高度角 |
| `confidence_score` | `float` | 是 | 无 | 质量分 |
| `forecast_mode` | `str` | 是 | `"open_meteo_adjusted"` | open_meteo_adjusted/clear_sky_fallback |
| `weather_data_status` | `str` | 是 | 无 | 继承 WeatherPoint 状态 |
| `fallback_reason` | `str | None` | 否 | `None` | fallback 原因 |

### OpenMeteoRawRecord

| 字段名 | 类型 | 必需 | 默认值 | 说明 |
| --- | --- | --- | --- | --- |
| `site_id` | `str` | 是 | 无 | site ID |
| `issue_ts_ms` | `int` | 是 | 无 | issue epoch ms |
| `provider` | `str` | 是 | `"open-meteo"` | provider |
| `issue_time_iso` | `str` | 是 | 无 | issue ISO |
| `fetched_at_ts_ms` | `int` | 是 | 无 | fetch epoch ms |
| `fetched_at_iso` | `str` | 是 | 无 | fetch ISO |
| `request_params_json` | `str` | 是 | 无 | 请求参数 JSON |
| `http_status` | `int | None` | 否 | `None` | HTTP status |
| `response_json` | `str | None` | 否 | `None` | 原始响应 JSON |
| `response_sha256` | `str | None` | 否 | `None` | 响应 hash |
| `forecast_horizon_hours` | `int` | 是 | `24` | horizon |
| `interval_minutes` | `int` | 是 | `15` | interval |
| `timezone` | `str` | 是 | 无 | resolved timezone |
| `model_version` | `str` | 是 | 无 | model version |
| `error_message` | `str | None` | 否 | `None` | 错误摘要，不含密钥 |

### RunSummary

| 字段名 | 类型 | 必需 | 默认值 | 说明 |
| --- | --- | --- | --- | --- |
| `site_id` | `str` | 是 | 无 | site ID |
| `resolved_timezone` | `str` | 是 | 无 | timezone |
| `issue_time` | `datetime` | 是 | 无 | issue time |
| `forecast_start` | `datetime` | 是 | 无 | 第一个 target |
| `forecast_end` | `datetime` | 是 | 无 | coverage end |
| `point_count` | `int` | 是 | `96` | 点数 |
| `max_forecast_power_kw` | `float` | 是 | 无 | 最大功率 |
| `total_forecast_energy_kwh` | `float` | 是 | 无 | 总电量 |
| `weather_provider` | `str` | 是 | 无 | fixture/open-meteo |
| `forecast_mode` | `str` | 是 | 无 | forecast mode |
| `fallback_reason` | `str | None` | 否 | `None` | fallback reason |

## 18. Tablestore schema 设计

### `weather_openmeteo_raw`

主键顺序：

| 主键 | 类型 | 含义 |
| --- | --- | --- |
| `site_id` | STRING | site ID |
| `issue_ts_ms` | INTEGER | issue time UTC epoch ms |
| `provider` | STRING | `open-meteo` |

属性列：

| 属性 | 类型 | 含义 |
| --- | --- | --- |
| `issue_time_iso` | STRING | issue ISO |
| `fetched_at_ts_ms` | INTEGER | fetch epoch ms |
| `fetched_at_iso` | STRING | fetch ISO |
| `request_params_json` | STRING | 请求参数 |
| `http_status` | INTEGER | HTTP status |
| `response_json` | STRING | 原始响应 |
| `response_sha256` | STRING | 响应 hash |
| `forecast_horizon_hours` | INTEGER | 24 |
| `interval_minutes` | INTEGER | 15 |
| `timezone` | STRING | resolved timezone |
| `model_version` | STRING | model version |
| `error_message` | STRING | 错误摘要 |

写入：

- 正常运行：1 行。
- fallback：1 行 raw error record。
- dry-run：0 行。

### `weather_openmeteo_points`

主键顺序：

| 主键 | 类型 | 含义 |
| --- | --- | --- |
| `site_id` | STRING | site ID |
| `issue_ts_ms` | INTEGER | issue epoch ms |
| `target_ts_ms` | INTEGER | target epoch ms |

属性列：

| 属性 | 类型 | 含义 |
| --- | --- | --- |
| `issue_time_iso` | STRING | issue ISO |
| `target_time_iso` | STRING | target ISO |
| `horizon_minutes` | INTEGER | horizon |
| `temperature_2m_c` | DOUBLE | air temperature |
| `cloud_cover_percent` | DOUBLE | cloud cover |
| `shortwave_radiation_wm2` | DOUBLE | shortwave |
| `direct_radiation_wm2` | DOUBLE | direct |
| `direct_normal_irradiance_wm2` | DOUBLE | DNI |
| `diffuse_radiation_wm2` | DOUBLE | diffuse |
| `global_tilted_irradiance_wm2` | DOUBLE | GTI |
| `global_tilted_irradiance_instant_wm2` | DOUBLE | GTI instant |
| `weather_code` | INTEGER | weather code |
| `is_day` | INTEGER | day flag |
| `provider` | STRING | open-meteo/fixture |
| `timezone` | STRING | resolved timezone |
| `raw_available` | BOOLEAN | raw available |
| `weather_data_status` | STRING | open_meteo/partial/fallback |
| `fallback_reason` | STRING | fallback reason |
| `created_at_ts_ms` | INTEGER | created epoch ms |

写入：

- 正常运行：96 行。
- fallback：96 行，缺失天气数值字段不写入。
- dry-run：0 行。

### `pv_forecast`

主键顺序：

| 主键 | 类型 | 含义 |
| --- | --- | --- |
| `site_id` | STRING | site ID |
| `issue_ts_ms` | INTEGER | issue epoch ms |
| `target_ts_ms` | INTEGER | target epoch ms |

属性列：

| 属性 | 类型 | 含义 |
| --- | --- | --- |
| `issue_time_iso` | STRING | issue ISO |
| `target_time_iso` | STRING | target ISO |
| `horizon_minutes` | INTEGER | horizon |
| `forecast_power_kw` | DOUBLE | forecast power |
| `forecast_energy_kwh` | DOUBLE | forecast energy |
| `clear_sky_power_kw` | DOUBLE | clear-sky power |
| `clear_sky_poa_wm2` | DOUBLE | clear-sky POA |
| `weather_adjusted_poa_wm2` | DOUBLE | weather adjusted POA |
| `weather_factor` | DOUBLE | weather factor |
| `temperature_factor` | DOUBLE | temperature factor |
| `system_derate_factor` | DOUBLE | derate |
| `site_factor` | DOUBLE | site factor |
| `pv_capacity_kwp` | DOUBLE | capacity |
| `inverter_rated_power_kw` | DOUBLE | inverter cap |
| `panel_tilt_degree` | DOUBLE | tilt |
| `panel_azimuth_compass_degree` | DOUBLE | compass azimuth |
| `open_meteo_azimuth_degree` | DOUBLE | Open-Meteo azimuth |
| `weather_provider` | STRING | provider |
| `weather_issue_ts_ms` | INTEGER | weather issue |
| `model_version` | STRING | model version |
| `confidence_score` | DOUBLE | confidence |
| `forecast_mode` | STRING | open_meteo_adjusted/clear_sky_fallback |
| `weather_data_status` | STRING | open_meteo/partial/fallback |
| `fallback_reason` | STRING | fallback reason |
| `created_at_ts_ms` | INTEGER | created epoch ms |

写入：

- 正常运行：96 行。
- fallback：96 行。
- dry-run：0 行。

## 19. 自动建表设计

Phase 2B 才实现自动建表。

规则：

- `create_tables_if_not_exists=true` 时检查并创建缺失表。
- 已存在表不重建。
- 已存在表主键 schema 不兼容时报错。
- 不 delete table。
- 不 drop table。
- 不做破坏性迁移。
- TTL 永久。
- `max_version=1`。
- reserved throughput 使用开发阶段默认/0 CU 配置。
- batch write 每批不超过 100 行。

模块职责：

- `TablestoreSchemaManager.list_tables()` 获取现有表。
- `TablestoreSchemaManager.describe_table(name)` 检查主键 schema。
- `TablestoreSchemaManager.create_missing_table(name)` 创建缺失表。
- `TablestoreWriter.batch_write(table, rows)` 分批写入。

失败行为：

- schema 不兼容 -> `TablestoreSchemaError`。
- 写入失败 -> `TablestoreWriteError`，错误包含表名和尝试行数，不包含密钥。

## 20. CLI 设计

Phase 1 命令：

```bash
python -m pv_forecast run --config config/site.example.yaml --dry-run
```

Phase 2A 命令：

```bash
python -m pv_forecast run --config config/site.yaml --live-weather --dry-run
```

Phase 2B 命令：

```bash
python -m pv_forecast run --config config/site.yaml
```

参数：

- `--config`: YAML 配置路径，必需。
- `--dry-run`: 不写 Tablestore，不读取真实密钥。
- `--live-weather`: dry-run 下使用真实 Open-Meteo；Phase 1 禁止，Phase 2A 启用。
- `--log-level`: 建议添加，可选值 `DEBUG/INFO/WARNING/ERROR`，默认 `INFO`。

行为：

- Phase 1 中 `--dry-run` 默认必须使用 fixture/mock，不访问真实 Open-Meteo。
- Phase 1 中如果用户传 `--live-weather`，应返回清晰错误或提示该能力属于 Phase 2A。
- 无 `--dry-run` 时属于 Phase 2B 真实写入路径。

## 21. dry-run 输出设计

dry-run 输出必须包含：

- `site_id`
- `resolved_timezone`
- `issue_time`
- `forecast_start`
- `forecast_end`
- `point_count`
- `max_forecast_power_kw`
- `total_forecast_energy_kwh`
- `weather_provider`
- `forecast_mode`
- first 3 forecast points
- last 3 forecast points

建议输出示意：

```text
PV Forecast Dry Run
site_id: 1
resolved_timezone: Australia/Adelaide
issue_time: 2026-07-02T...
forecast_start: ...
forecast_end: ...
point_count: 96
max_forecast_power_kw: ...
total_forecast_energy_kwh: ...
weather_provider: fixture
forecast_mode: open_meteo_adjusted

first_points:
  - target_time=..., power_kw=..., energy_kwh=..., confidence=...

last_points:
  - target_time=..., power_kw=..., energy_kwh=..., confidence=...
```

dry-run 不打印：

- AccessKey。
- credential CSV 内容。
- 完整 Open-Meteo response。
- 完整环境变量。

## 22. 日志设计

允许记录：

- config path。
- site_id。
- resolved timezone。
- forecast issue time。
- point count。
- provider mode。
- fallback reason。
- table creation status。
- table write counts。
- Open-Meteo request success/failure。

禁止记录：

- AccessKey ID。
- AccessKey Secret。
- credential CSV 内容。
- 完整环境变量。
- 真实密钥路径以外的敏感详情。
- 原始凭证异常上下文。

日志级别：

- `INFO`: 正常流程摘要。
- `WARNING`: 字段缺失降级、fallback。
- `ERROR`: 配置失败、凭证失败、Tablestore 失败。
- `DEBUG`: 仅允许不含密钥的结构信息。

## 23. 错误处理设计

| 错误 | 触发条件 | 是否允许 fallback | Phase 1 行为 | Phase 2A 行为 | Phase 2B 行为 | 日志要求 |
| --- | --- | --- | --- | --- | --- | --- |
| `ConfigError` | YAML 缺失、字段非法 | 否 | 失败退出 | 失败退出 | 失败退出 | 记录字段名，不含密钥 |
| `TimezoneError` | timezone auto 失败或 IANA 无效 | 否 | 失败退出 | 失败退出 | 失败退出 | 记录坐标和配置值 |
| `OpenMeteoError` | HTTP/timeout/status error | 是 | fixture 路径通常不触发 | clear-sky fallback | clear-sky fallback + raw error | 不记录敏感信息 |
| `WeatherParsingError` | JSON/time 不足 96 点 | 是 | fixture 无效则测试失败或 fallback | fallback | fallback + raw error | 记录缺失字段 |
| `ForecastGenerationError` | pvlib 计算失败、点数不一致 | 否 | 失败退出 | 失败退出 | 失败退出 | 记录 site_id 和点数 |
| `CredentialError` | 环境变量/CSV 缺失或非法 | 否 | 不应触发 | 不应触发 | 失败退出 | 不记录凭证值 |
| `TablestoreSchemaError` | 表主键不兼容、建表失败 | 否 | 不应触发 | 不应触发 | 失败退出 | 记录表名 |
| `TablestoreWriteError` | batch write 失败 | 否 | 不应触发 | 不应触发 | 失败退出 | 记录表名和行数 |

## 24. 测试设计

测试文件：

- `test_config.py`
- `test_credentials.py`
- `test_time_utils.py`
- `test_solar_geometry.py`
- `test_open_meteo_client.py`
- `test_weather_parser.py`
- `test_pv_baseline.py`
- `test_forecast_service.py`
- `test_tablestore_writer.py`
- `test_cli.py`

必须覆盖：

- `timezone="auto"` -> `Australia/Adelaide`。
- azimuth conversion。
- dry-run 不读取密钥。
- dry-run 不访问真实 Open-Meteo。
- dry-run 不连接 Tablestore。
- 96 个点。
- 夜间功率 0。
- 功率不超过 10 kW。
- GTI instant 缺失 -> GTI。
- GTI 缺失 -> shortwave。
- shortwave 缺失 -> cloud_cover。
- `temperature_2m` 缺失 -> `temperature_factor=1.0`。
- `is_day` 缺失 -> solar_elevation。
- `weather_code` 缺失不影响预测。
- Open-Meteo 完全失败 -> clear-sky fallback。
- fallback weather rows 不写 `-999999`。
- Tablestore 主键顺序。
- 自动建表调用。

测试约束：

- 不访问真实 Open-Meteo。
- 不访问真实 Tablestore。
- 不读取真实 credential CSV。
- fake CSV 只能放在临时目录。

## 25. Phase 1 详细实现计划

### Step 1 创建目录

- 新增/修改文件：`pv_forecast/`、`tests/`、`config/`、`config/secrets/`。
- 输入：当前空代码仓库。
- 输出：目录骨架。
- 注意事项：不要创建真实 credential CSV。
- 测试点：`rg --files` 确认结构。

### Step 2 写 `pyproject.toml`

- 新增/修改文件：`pyproject.toml`。
- 输入：技术栈要求。
- 输出：Python >= 3.11、依赖、pytest、ruff 配置。
- 注意事项：不引入 FastAPI/Django/Celery/SQLAlchemy/Airflow。
- 测试点：`ruff check .` 能读取配置。

### Step 3 写 `.gitignore`

- 新增/修改文件：`.gitignore`。
- 输入：AGENTS 安全要求。
- 输出：忽略 `.env`、`config/secrets/*`、key/pem。
- 注意事项：保留 `.gitkeep` 和 `README.md`。
- 测试点：`git status --short` 不显示真实 CSV。

### Step 4 写 `site.example.yaml`

- 新增/修改文件：`config/site.example.yaml`。
- 输入：当前站点参数。
- 输出：完整 example config。
- 注意事项：不得包含 AccessKey。
- 测试点：config loading 单测。

### Step 5 写 config models

- 新增/修改文件：`pv_forecast/config.py`、`models/site_config.py`。
- 输入：YAML。
- 输出：validated config。
- 注意事项：错误信息包含字段名，不包含密钥。
- 测试点：缺字段、非法坐标、正常加载。

### Step 6 写 timezone resolver

- 新增/修改文件：`utils/time_utils.py`。
- 输入：timezone、latitude、longitude。
- 输出：resolved IANA timezone。
- 注意事项：不硬编码 UTC offset。
- 测试点：当前坐标 -> `Australia/Adelaide`。

### Step 7 写 azimuth conversion

- 新增/修改文件：`utils/solar_geometry.py`。
- 输入：compass degree。
- 输出：Open-Meteo azimuth。
- 注意事项：normalize to [-180, 180]。
- 测试点：0、90、180、270。

### Step 8 写 time window generator

- 新增/修改文件：`utils/time_utils.py`。
- 输入：issue time、interval、point count。
- 输出：forecast_start、96 target times。
- 注意事项：timezone-aware。
- 测试点：点数、间隔、epoch ms。

### Step 9 写 fixture weather provider

- 新增/修改文件：`services/weather_ingestion_service.py`、`tests/fixtures/`。
- 输入：target times。
- 输出：Open-Meteo-like fixture payload。
- 注意事项：Phase 1 不联网。
- 测试点：dry-run 使用 fixture。

### Step 10 写 weather parser

- 新增/修改文件：`models/weather.py`、`services/weather_ingestion_service.py`。
- 输入：payload、target times。
- 输出：96 `WeatherPoint`。
- 注意事项：字段缺失按设计处理，不用占位数。
- 测试点：降级路径。

### Step 11 写 clear-sky calculator

- 新增/修改文件：`algorithms/clearsky.py`。
- 输入：site config、target times。
- 输出：solar position、clear-sky POA。
- 注意事项：pvlib 输入 timezone-aware。
- 测试点：夜间 POA/功率为 0。

### Step 12 写 forecast service

- 新增/修改文件：`services/pv_forecast_service.py`、`models/forecast.py`。
- 输入：site、weather points、clear-sky baseline。
- 输出：96 forecast points。
- 注意事项：封顶、边界、confidence。
- 测试点：功率不超过 10 kW。

### Step 13 写 dry-run CLI

- 新增/修改文件：`__main__.py`、`cli.py`。
- 输入：`run --config ... --dry-run`。
- 输出：summary + first/last forecast points。
- 注意事项：不读密钥、不联网、不连接 Tablestore。
- 测试点：CLI mock 断言。

### Step 14 写 tests

- 新增/修改文件：`tests/*.py`。
- 输入：fixtures、fake temp CSV。
- 输出：覆盖必需测试。
- 注意事项：禁止真实外部服务。
- 测试点：pytest。

### Step 15 跑 pytest 和 ruff

- 新增/修改文件：无。
- 输入：代码和测试。
- 输出：通过结果。
- 注意事项：如果缺依赖，按环境要求安装或记录。
- 测试点：`pytest`、`ruff check .`。

## 26. Phase 2A 详细实现计划

目标：real Open-Meteo live dry-run，不写 Tablestore，不读取真实密钥。

步骤：

1. 在 `OpenMeteoClient` 中实现 `fetch_forecast()`。
2. 使用 `httpx` 和 `tenacity`。
3. 构造正式请求参数。
4. 支持 `--live-weather --dry-run`。
5. 解析真实 response。
6. 字段缺失时走分层降级。
7. 请求完全失败时生成 clear-sky fallback。
8. dry-run reporter 输出 provider mode、fallback reason。
9. 增加 OpenMeteoClient 单元测试，使用 mock transport，不真实联网。

验收：

- live dry-run 可手动运行。
- 不读取真实密钥。
- 不连接 Tablestore。

## 27. Phase 2B 详细实现计划

目标：自动建表 + Tablestore 写入。

步骤：

1. 实现 credentials loader。
2. 实现 Tablestore SDK wrapper。
3. 定义三张表 schema。
4. 实现 `ensure_tables()`。
5. 实现主键 schema 校验。
6. 实现 raw/weather/forecast row builders。
7. 实现 batch write，chunk size <= 100。
8. 接入真实运行 CLI。
9. Open-Meteo 完全失败时写 raw error、fallback weather rows、PV forecast。
10. 增加 fake Tablestore tests。

安全：

- 允许读取环境变量或 CSV 密钥。
- 不提交密钥。
- 不打印密钥。
- 真实写入前先检查 schema。

## 28. Phase 3 详细实现计划

目标：tests、README、安全清理。

步骤：

1. 补齐所有必需测试。
2. 运行 `pytest`。
3. 运行 `ruff check .`。
4. 写 README。
5. 写 `.env.example`。
6. 写 `config/secrets/README.md`。
7. 检查 `.gitignore`。
8. 用 `rg` 搜索可能泄露的 AccessKey 关键词。
9. 确认没有真实 credential CSV 被 git 跟踪。

README 必须包含：

- project scope。
- current limitations。
- installation。
- site config example。
- credential CSV placement。
- dry-run command。
- real run command。
- automatic Tablestore table creation。
- Tablestore table design。
- Open-Meteo notes。
- panel azimuth convention。
- security warning for AccessKey。
- troubleshooting。

## 29. 验收标准

Phase 1：

- dry-run 可执行。
- 生成 96 点。
- 使用 fixture/mock。
- 不访问真实 Open-Meteo。
- 不连接 Tablestore。
- 不读取真实 CSV。
- timezone `Australia/Adelaide`。
- 夜间为 0。
- 功率不超过 10 kW。
- `pytest` 通过。
- `ruff check .` 通过。

Phase 2A：

- `--live-weather --dry-run` 可执行。
- 能访问真实 Open-Meteo。
- 不写 Tablestore。
- 不读取真实密钥。
- 字段缺失降级正确。

Phase 2B：

- 真实运行可加载凭证。
- 自动建表按配置执行。
- 正常写 1 + 96 + 96 行。
- fallback 也生成 96 forecast points。
- Tablestore 失败报表名和行数，不泄露密钥。

Phase 3：

- README 完整。
- 安全清理完成。
- 无真实密钥泄露。

## 30. 风险与限制

- 澳大利亚 15 分钟天气数据可能由 hourly 数据插值得到。
- 第一版没有历史 PV 校正。
- 第一版使用空气温度近似组件温度。
- 单电站。
- 不做储能调度。
- 不做分时电价策略。
- 不做负载预测。
- 不做机器学习。
- Tablestore SDK 接口细节 Phase 2B 可能需要适配。
- Open-Meteo 字段可用性可能随地区或模型变化。
- 经纬度、容量、方位、倾角填错会直接影响预测。
- clear-sky fallback 不代表真实云量影响。

## 31. 禁止事项

- 禁止 Phase 1 访问真实 Open-Meteo。
- 禁止 Phase 1 连接 Tablestore。
- 禁止 Phase 1 读取真实 credential CSV。
- 禁止硬编码 AccessKey。
- 禁止提交 `config/secrets/aliyun_tablestore_credentials.csv`。
- 禁止使用 `-999999` sentinel。
- 禁止自动删除或重建 Tablestore 表。
- 禁止 drop table。
- 禁止 delete table。
- 禁止破坏性迁移。
- 禁止引入储能调度。
- 禁止引入电价策略。
- 禁止引入负载预测。
- 禁止引入机器学习训练。
- 禁止引入 Web frontend。

## 32. 待人工确认问题

无。

当前没有阻塞 Phase 1 的待确认问题。Phase 1 可以在用户明确要求进入编码后开始。
