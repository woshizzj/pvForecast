# 06 Tablestore Schema

## 设计目标

定义阿里云 Tablestore 宽表模型、主键顺序、属性列和写入策略，保证真实运行阶段可自动建表并写入预测结果。

## 具体方案

使用三张宽表：

1. `weather_openmeteo_raw`
2. `weather_openmeteo_points`
3. `pv_forecast`

`weather_openmeteo_raw` primary key：

```text
site_id STRING
issue_ts_ms INTEGER
provider STRING
```

`weather_openmeteo_points` primary key：

```text
site_id STRING
issue_ts_ms INTEGER
target_ts_ms INTEGER
```

`pv_forecast` primary key：

```text
site_id STRING
issue_ts_ms INTEGER
target_ts_ms INTEGER
```

正常运行写入：

- 1 row to `weather_openmeteo_raw`
- 96 rows to `weather_openmeteo_points`
- 96 rows to `pv_forecast`

`weather_openmeteo_points` 需要在 AGENTS.md 字段基础上增加两个状态属性：

```text
weather_data_status STRING
fallback_reason STRING
```

正常 Open-Meteo 解析行写 `weather_data_status="open_meteo"`，`fallback_reason` 可不写。Open-Meteo 完全失败的 fallback 行写 `raw_available=false`、`weather_data_status="fallback"`、`fallback_reason="open_meteo_request_failed"`，缺失的天气数值字段不写入。

## 关键约束

- 使用 Tablestore wide table，不使用 time-series model。
- 使用 Python SDK ordered list-of-tuples form 构造 primary keys 和 attributes。
- `create_tables_if_not_exists=true` 时，写入前检查并创建缺失表。
- 表已存在时不重建。
- 表已存在但主键 schema 不兼容时抛出清晰错误。
- 不调用 delete/drop table，不执行破坏性迁移。
- table options 使用永久 TTL、`max_version=1`。
- batch write 每批不超过 100 行。

## 边界情况

- Open-Meteo 完全失败时写 1 行 raw error record、96 行 fallback weather points、96 行 clear-sky PV forecast。
- fallback weather points 不使用 `-999999`；缺失天气数值字段不写入。
- dry-run 不连接 Tablestore、不建表、不写行。
- 某批 batch write 失败时，应报告表名、尝试行数和失败行信息摘要，不包含密钥。
- 自动建表失败时，真实运行应停止，避免写入部分表造成数据不一致。

## 待人工确认的问题

无
