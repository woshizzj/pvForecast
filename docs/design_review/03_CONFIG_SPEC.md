# 03 Config Spec

## 设计目标

定义 `config/site.yaml` 和 `config/site.example.yaml` 的配置结构，确保站点参数、Tablestore 参数和凭证路径清晰分离。

## 具体方案

采用 AGENTS.md 的嵌套结构：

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

tablestore:
  endpoint: "https://pvForecast.cn-shanghai.ots.aliyuncs.com"
  instance_name: "pvForecast"
  credentials_csv_path: "config/secrets/aliyun_tablestore_credentials.csv"
  create_tables_if_not_exists: true
```

`expected_timezone_after_auto_detect` 不作为运行配置字段；测试通过经纬度断言 timezone 自动识别结果。

## 关键约束

- 站点元数据必须来自 YAML，不从关系型数据库读取。
- YAML 不得包含 AccessKey ID 或 AccessKey Secret。
- `timezone` 为 `"auto"` 时使用 `timezonefinder`；为具体 IANA timezone 时直接使用并验证有效性。
- 当前坐标 `-35.0847036, 138.5910657` 在 `timezone="auto"` 时应识别为 `Australia/Adelaide`。
- `panel_azimuth_compass_degree=0` 表示指南针北向，对于澳洲住宅 PV 是合理默认，不得自动改写用户配置。

## 边界情况

- `inverter_rated_power_kw` 缺失时，预测功率上限使用 `pv_capacity_kwp`。
- 必填字段缺失时，配置验证应报告字段名并阻止 API 调用。
- 经纬度越界、容量小于等于 0、derate/site factor 不合理时，应通过配置验证失败。
- `tablestore` 缺失时，dry-run 可以继续；真实运行需要清晰报错。

## 待人工确认的问题

- 真实运行时 `tablestore` 是否必须完整存在，还是允许 endpoint/instance 通过环境变量补充。
