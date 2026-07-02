# Phase 1 执行操作步骤和指令

本文档说明如何在本地执行 Phase 1 fixture/mock dry-run，并验证当前实现满足 Phase 1 边界。

## 1. 进入项目目录

```bash
cd /Users/emptyzzj/Documents/pvForecast
```

## 2. 创建并启用虚拟环境

如果 `.venv` 已存在，可以跳过创建步骤。

```bash
python3 -m venv .venv
source .venv/bin/activate
```

确认 Python 版本：

```bash
python --version
```

期望 Python 版本为 `3.11` 或更高。

## 3. 安装 Phase 1 依赖

```bash
python -m pip install -e '.[dev]'
```

说明：

- 该命令只安装本项目 Phase 1 dry-run、测试和 lint 所需依赖。
- 不会读取真实 Tablestore 密钥。
- 不会连接 Tablestore。
- 不会创建任何真实数据表。

## 4. 执行 Phase 1 dry-run

```bash
python -m pv_forecast run --config config/site.example.yaml --dry-run
```

期望输出包含：

- `PV Forecast Dry Run`
- `site_id: 1`
- `resolved_timezone: Australia/Adelaide`
- `point_count: 96`
- `weather_provider: fixture`
- `first_points`
- `last_points`

Phase 1 dry-run 必须使用 fixture/mock 天气数据，不访问真实 Open-Meteo。

## 5. 运行单元测试

```bash
pytest
```

当前期望结果：

```text
21 passed
```

测试覆盖重点：

- config 加载和校验。
- `timezone="auto"` -> `Australia/Adelaide`。
- Open-Meteo azimuth 转换。
- 96 个 15 分钟 target times。
- dry-run 不访问真实 Open-Meteo。
- dry-run 不连接 Tablestore。
- dry-run 不读取真实 credential CSV。
- 缺字段降级逻辑。
- 夜间功率为 0。
- 功率不超过 10 kW。
- 不使用 `-999999` sentinel。

## 6. 运行 ruff 检查

```bash
ruff check .
```

期望结果：

```text
All checks passed!
```

## 7. 可选：不启用虚拟环境时的等价命令

如果不执行 `source .venv/bin/activate`，可以直接使用 `.venv` 下的命令：

```bash
.venv/bin/python -m pv_forecast run --config config/site.example.yaml --dry-run
.venv/bin/pytest
.venv/bin/ruff check .
```

## 8. Phase 1 禁止操作

Phase 1 执行和验证时禁止：

- 不要运行真实 Open-Meteo live dry-run。
- 不要传入 `--live-weather`。
- 不要执行无 `--dry-run` 的真实写入命令。
- 不要创建 `config/site.yaml`。
- 不要创建 `config/secrets/aliyun_tablestore_credentials.csv`。
- 不要读取真实 credential CSV。
- 不要连接 Tablestore。
- 不要自动建表。
- 不要调用 Tablestore 写入。

以下命令属于后续阶段，本阶段不要执行：

```bash
python -m pv_forecast run --config config/site.yaml --live-weather --dry-run
python -m pv_forecast run --config config/site.yaml
```

## 9. 安全边界检查

确认没有创建真实配置或密钥文件：

```bash
find config -maxdepth 3 -type f | sort
```

Phase 1 期望只看到：

```text
config/secrets/.gitkeep
config/secrets/README.md
config/site.example.yaml
```

检查是否误引入 Tablestore/真实写入相关实现：

```bash
rg -n -- "batch_write|create_table|delete_table|drop_table|fetch_forecast|aliyun_tablestore_credentials" pv_forecast tests config
```

允许出现：

- 文档性路径字符串。
- 测试中用于断言 dry-run 不读取真实 credential CSV 的字符串。
- Phase 1 config model 中保留的后续阶段字段。

不应出现：

- 真实 HTTP fetch 实现。
- Tablestore SDK client 初始化。
- 自动建表实现。
- batch write 实现。

## 10. 常见问题

### `ModuleNotFoundError`

通常是依赖未安装或未启用虚拟环境。

处理：

```bash
source .venv/bin/activate
python -m pip install -e '.[dev]'
```

### `pytest` 或 `ruff` 命令不存在

使用虚拟环境命令：

```bash
.venv/bin/pytest
.venv/bin/ruff check .
```

### dry-run 提示 Phase 2 未实现

如果传入了 `--live-weather` 或没有传 `--dry-run`，会触发 Phase 1 边界保护。

正确命令：

```bash
python -m pv_forecast run --config config/site.example.yaml --dry-run
```
