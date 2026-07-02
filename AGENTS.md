# AGENTS.md

## Project

This repository implements a Python MVP for PV generation forecasting.

The project is currently in development stage and supports one configured PV site only.

The first release must only implement PV generation forecasting. It must not implement battery scheduling, time-of-use tariff optimization, load forecasting, or machine learning training.

## Scope

### In scope

- Read a single PV site from `config/site.yaml`.
- Auto-detect site timezone when `timezone: "auto"`.
- Fetch 24-hour weather forecast from Open-Meteo.
- Use 15-minute forecast interval.
- Generate 96 PV forecast points.
- Store Open-Meteo raw response in Alibaba Cloud Tablestore.
- Store parsed weather points in Alibaba Cloud Tablestore.
- Store PV forecast points in Alibaba Cloud Tablestore.
- Automatically create required Tablestore tables when configured.
- Provide CLI command:

```bash
python -m pv_forecast run --config config/site.yaml
```

- Provide dry-run command:

```bash
python -m pv_forecast run --config config/site.yaml --dry-run
```

### Out of scope

Do not implement:

- Battery charge/discharge scheduling.
- TOU tariff strategy.
- Flatpeak tariff integration.
- Load forecasting.
- LightGBM, XGBoost, LSTM, Transformer, or any ML training pipeline.
- Multi-site management.
- Relational database integration.
- User account management.
- Web frontend.
- Production-grade revenue calculation.

## Technology

Use:

- Python >= 3.11
- httpx
- pydantic
- PyYAML
- tablestore
- pvlib
- pandas
- numpy
- tenacity
- timezonefinder
- pytest
- ruff

Do not introduce heavy frameworks unless necessary.

Do not add FastAPI, Django, Celery, SQLAlchemy, or Airflow in the MVP unless explicitly requested.

## Current Site

The current development site is:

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
```

When `timezone` is `"auto"`, infer IANA timezone from latitude and longitude.

For the current coordinates, the expected timezone is:

```text
Australia/Adelaide
```

Do not hardcode UTC offsets. Use timezone-aware datetimes and IANA timezone names.

## Configuration

Site metadata must come from YAML config.

Do not read site metadata from a relational database.

Use `config/site.example.yaml` as the example file.

The real `config/site.yaml` may contain non-secret deployment information but must not contain AccessKey secrets.

Tablestore endpoint and instance name may be configured in YAML:

```yaml
tablestore:
  endpoint: "https://pvForecast.cn-shanghai.ots.aliyuncs.com"
  instance_name: "pvForecast"
  credentials_csv_path: "config/secrets/aliyun_tablestore_credentials.csv"
  create_tables_if_not_exists: true
```

Do not put AccessKey ID or AccessKey Secret in YAML.

## Credential Handling

Credentials must be loaded securely.

Preferred order:

1. Environment variables:
   - `TABLESTORE_ACCESS_KEY_ID`
   - `TABLESTORE_ACCESS_KEY_SECRET`

2. CSV file:
   - `config/secrets/aliyun_tablestore_credentials.csv`

The CSV may use one of these header styles:

```text
AccessKey ID, AccessKey Secret
AccessKeyId, AccessKeySecret
access_key_id, access_key_secret
```

The parser must tolerate:

- UTF-8 BOM
- leading/trailing spaces
- case differences
- underscores or spaces in column names

Never commit real credential files.

Never print credentials.

Never log credentials.

Never include credential values in README, tests, config, fixtures, exceptions, or debug output.

`config/secrets/` must be ignored by Git except for placeholder files.

Required `.gitignore` entries:

```gitignore
.env
config/secrets/*
!config/secrets/.gitkeep
!config/secrets/README.md
*.key
*.pem
```

Unit tests must use fake temporary credential files only.

Dry-run mode must not require credentials.

## Panel Orientation

The config uses compass azimuth:

- `0` = North
- `90` = East
- `180` = South
- `270` = West

Open-Meteo uses a different azimuth convention:

- `0` = South
- `-90` = East
- `90` = West
- `±180` = North

Convert with:

```python
open_meteo_azimuth = normalize_to_minus_180_180(
    panel_azimuth_compass_degree - 180
)
```

Test examples:

- compass `0` -> Open-Meteo `-180` or `180`
- compass `90` -> Open-Meteo `-90`
- compass `180` -> Open-Meteo `0`
- compass `270` -> Open-Meteo `90`

The current site is in Australia. A compass azimuth of `0` means north-facing panels, which is a reasonable default for Australian residential PV.

Do not override user-provided panel orientation automatically.

## Open-Meteo

Use Open-Meteo Forecast API:

```text
https://api.open-meteo.com/v1/forecast
```

Request 24 hours with 15-minute interval:

```text
forecast_minutely_15=96
```

Use these `minutely_15` variables when supported:

```text
temperature_2m
cloud_cover
shortwave_radiation
direct_radiation
direct_normal_irradiance
diffuse_radiation
global_tilted_irradiance
global_tilted_irradiance_instant
weather_code
is_day
```

Include:

```text
tilt={panel_tilt_degree}
azimuth={open_meteo_azimuth_degree}
timezone={site_timezone}
```

The client must tolerate missing variables and apply fallback logic.

Do not hard fail the whole forecast if optional weather variables are missing.

If Open-Meteo rejects one optional variable, retry with a reduced variable list before falling back to clear-sky only.

## Forecast Time Rules

Use timezone-aware datetimes everywhere.

`forecast_issue_time` is the program run start time.

Store:

- ISO datetime string
- UTC epoch milliseconds

Use Open-Meteo returned target times for `target_time`.

Normalize the forecast window to the next 15-minute boundary and generate exactly 96 forecast points.

If Open-Meteo returns more than 96 points, select the first 96 target times in the forecast window.

All target times must be 15 minutes apart.

## Forecast Algorithm

Use the MVP formula:

```text
forecast_power_kw =
  clear_sky_power_kw
  × weather_factor
  × temperature_factor
  × system_derate_factor
  × site_factor
```

Use pvlib to calculate:

- solar position
- clear-sky irradiance
- POA irradiance
- clear-sky PV power baseline

Use:

```text
clear_sky_power_kw = pv_capacity_kwp × clear_sky_poa_wm2 / 1000
```

Boundary rules:

- If `is_day == 0`, forecast power must be `0`.
- If `solar_elevation <= 0`, forecast power must be `0`.
- If `clear_sky_poa_wm2 <= 0`, forecast power must be `0`.
- Forecast power must be greater than or equal to `0`.
- Forecast power must not exceed `inverter_rated_power_kw`.
- If `inverter_rated_power_kw` is missing, cap by `pv_capacity_kwp`.
- For 15-minute interval, `forecast_energy_kwh = forecast_power_kw * 0.25`.

## Weather Factor

Priority:

1. `global_tilted_irradiance_instant`
2. `global_tilted_irradiance`
3. `shortwave_radiation`
4. `cloud_cover`
5. fallback to `1.0`

Rules:

```text
if weather_poa_wm2 exists and clear_sky_poa_wm2 > 0:
    weather_factor = weather_poa_wm2 / clear_sky_poa_wm2
    clamp to [0.0, 1.10]

elif shortwave_radiation exists and clear_sky_ghi > 0:
    weather_factor = shortwave_radiation / clear_sky_ghi
    clamp to [0.0, 1.10]

elif cloud_cover exists:
    weather_factor = 1 - 0.75 * cloud_cover / 100
    clamp to [0.05, 1.0]

else:
    weather_factor = 1.0
```

## Temperature Factor

Use air temperature approximation:

```text
temperature_factor = 1 - 0.004 * max(0, temperature_2m_c - 25)
```

Clamp:

```text
temperature_factor in [0.85, 1.05]
```

Do not implement module temperature modeling in the MVP.

## Confidence Score

Use:

- `0.90`: Open-Meteo success and GTI/GTI instant, temperature, and is_day are available.
- `0.75`: Open-Meteo success but GTI is missing; GHI or cloud fallback is used.
- `0.50`: Open-Meteo success but many fields are missing.
- `0.30`: Open-Meteo failed and clear-sky fallback is used.

## Alibaba Cloud Tablestore

Use Tablestore wide tables.

Do not use Tablestore time-series model in the MVP.

Instance:

```text
endpoint: https://pvForecast.cn-shanghai.ots.aliyuncs.com
instance_name: pvForecast
```

Credentials must come from environment variables or the ignored CSV file.

Never hardcode credentials.

Never commit credential CSV files.

Never log AccessKey ID or AccessKey Secret.

Use the Python SDK's ordered list-of-tuples form for primary keys and attribute columns.

## Automatic Table Creation

If `create_tables_if_not_exists=true`, create missing tables automatically.

Rules:

- Check whether each required table exists before writing.
- If the table exists, do not recreate it.
- If the table exists with incompatible primary key schema, raise a clear error.
- Do not delete any table.
- Do not drop any table.
- Do not automatically migrate destructive schema changes.
- Use permanent TTL.
- Use `max_version=1`.
- Use development-stage default/0 reserved throughput when supported by the SDK.

Required tables:

- `weather_openmeteo_raw`
- `weather_openmeteo_points`
- `pv_forecast`

## Tablestore Tables

### weather_openmeteo_raw

Primary key:

```text
site_id STRING
issue_ts_ms INTEGER
provider STRING
```

Attributes:

```text
issue_time_iso STRING
fetched_at_ts_ms INTEGER
fetched_at_iso STRING
request_params_json STRING
http_status INTEGER
response_json STRING
response_sha256 STRING
forecast_horizon_hours INTEGER
interval_minutes INTEGER
timezone STRING
model_version STRING
error_message STRING
```

### weather_openmeteo_points

Primary key:

```text
site_id STRING
issue_ts_ms INTEGER
target_ts_ms INTEGER
```

Attributes:

```text
issue_time_iso STRING
target_time_iso STRING
horizon_minutes INTEGER
temperature_2m_c DOUBLE
cloud_cover_percent DOUBLE
shortwave_radiation_wm2 DOUBLE
direct_radiation_wm2 DOUBLE
direct_normal_irradiance_wm2 DOUBLE
diffuse_radiation_wm2 DOUBLE
global_tilted_irradiance_wm2 DOUBLE
global_tilted_irradiance_instant_wm2 DOUBLE
weather_code INTEGER
is_day INTEGER
provider STRING
timezone STRING
raw_available BOOLEAN
created_at_ts_ms INTEGER
```

### pv_forecast

Primary key:

```text
site_id STRING
issue_ts_ms INTEGER
target_ts_ms INTEGER
```

Attributes:

```text
issue_time_iso STRING
target_time_iso STRING
horizon_minutes INTEGER
forecast_power_kw DOUBLE
forecast_energy_kwh DOUBLE
clear_sky_power_kw DOUBLE
clear_sky_poa_wm2 DOUBLE
weather_adjusted_poa_wm2 DOUBLE
weather_factor DOUBLE
temperature_factor DOUBLE
system_derate_factor DOUBLE
site_factor DOUBLE
pv_capacity_kwp DOUBLE
inverter_rated_power_kw DOUBLE
panel_tilt_degree DOUBLE
panel_azimuth_compass_degree DOUBLE
open_meteo_azimuth_degree DOUBLE
weather_provider STRING
weather_issue_ts_ms INTEGER
model_version STRING
confidence_score DOUBLE
created_at_ts_ms INTEGER
```

## Write Strategy

A normal run writes:

- 1 row to `weather_openmeteo_raw`
- 96 rows to `weather_openmeteo_points`
- 96 rows to `pv_forecast`

Use batch writes.

Use chunks of no more than 100 rows.

If `--dry-run` is enabled:

- Do not connect to Tablestore unless explicitly required for validation.
- Do not require credentials.
- Do not write any row.
- Print summary only.

## Error Handling

Open-Meteo failure:

- Do not crash immediately.
- Generate clear-sky fallback forecast.
- Set confidence score to `0.30`.
- Write raw error record if Tablestore is available and not in dry-run.
- Log the error without leaking secrets.

Tablestore failure:

- Raise an exception.
- Include table name and number of rows attempted.
- Do not include secrets in logs.

Config validation failure:

- Raise a clear validation error.
- Include missing field names.
- Do not proceed with API calls.

Credential failure:

- Real run should fail with a clear error.
- Dry-run should not fail only because credentials are missing.
- Never print actual credential values.

## Logging

Use structured, readable logs.

Log:

- config file path
- site_id
- resolved timezone
- forecast issue time
- target forecast count
- Open-Meteo request success/failure
- number of weather points parsed
- number of forecast points generated
- Tablestore table creation status
- Tablestore write counts

Do not log:

- AccessKey ID
- AccessKey Secret
- full environment variables
- credential CSV contents

## Testing

Unit tests must not call real Open-Meteo.

Unit tests must not call real Tablestore.

Unit tests must not read real credential files from `config/secrets`.

Use mocks/fakes.

Required tests:

- config loading
- timezone auto-detection
- Open-Meteo azimuth conversion
- credentials loader with fake CSV
- Open-Meteo response parsing
- PV baseline generation
- night-time forecast equals zero
- forecast capped by inverter power
- forecast point count equals 96
- dry-run does not write to Tablestore
- dry-run does not require credentials
- Tablestore row builder uses correct primary key order
- automatic table creation is invoked when enabled
- fallback forecast on Open-Meteo failure

Commands:

```bash
pytest
ruff check .
```

Both must pass.

## README Requirements

README must include:

- project scope
- current limitations
- installation
- site config example
- credential CSV placement
- dry-run command
- real run command
- automatic Tablestore table creation
- Tablestore table design
- Open-Meteo notes
- panel azimuth convention
- security warning for AccessKey
- troubleshooting section

Current limitations must state:

- Single-site only.
- PV forecast only.
- No battery scheduling.
- No tariff optimization.
- No load forecast.
- No ML model.
- No historical PV correction.
- 15-minute weather data may be interpolated depending on Open-Meteo model coverage.
- Air temperature is used as a simple approximation for module temperature.
