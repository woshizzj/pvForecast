# 02 Project Structure

## 设计目标

规划后续代码和文档结构，保证 MVP 结构清晰、测试可隔离、真实凭证不会进入版本控制。

## 具体方案

建议 Phase 1 到 Phase 3 形成如下结构：

```text
pvForecast/
  README.md
  AGENTS.md
  pyproject.toml
  .env.example
  .gitignore
  config/
    site.example.yaml
    secrets/
      .gitkeep
      README.md
  pv_forecast/
    __init__.py
    __main__.py
    cli.py
    config.py
    logging_config.py
    clients/
      open_meteo_client.py
      tablestore_client.py
    models/
      site_config.py
      weather.py
      forecast.py
    services/
      weather_ingestion_service.py
      pv_forecast_service.py
      tablestore_writer.py
    algorithms/
      clearsky.py
      pv_baseline.py
    utils/
      credentials.py
      time_utils.py
      json_utils.py
  tests/
```

Phase 0 仅创建 `docs/design_review/` 下的审核文档，不创建业务代码。

## 关键约束

- `config/secrets/` 只能保存本地真实密钥文件和安全说明，不得提交真实 CSV。
- `.gitignore` 后续必须包含：

```gitignore
.env
config/secrets/*
!config/secrets/.gitkeep
!config/secrets/README.md
*.key
*.pem
```

- 测试只能使用临时 fake CSV，不能读取 `config/secrets/aliyun_tablestore_credentials.csv`。
- 业务代码应按配置、客户端、服务、算法、持久化、工具函数分层。

## 边界情况

- 如果已有同名文件，后续实现应先读取并保留用户改动，不能盲目覆盖。
- 如果项目根目录尚无 `pyproject.toml`，Phase 1 需要创建最小 Python 项目配置。
- 如果真实 `config/site.yaml` 不存在，dry-run 验收应使用 `config/site.example.yaml`。

## 待人工确认的问题

无
