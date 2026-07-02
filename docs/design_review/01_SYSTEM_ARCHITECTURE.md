# 01 System Architecture

## 设计目标

定义 MVP 的系统边界、数据流和模块职责，使 Phase 1 到 Phase 3 可以按层实现，并保持 dry-run 与真实写入路径清晰隔离。

## 具体方案

- CLI 入口解析 `run --config <path> [--dry-run]`。
- 配置层读取 YAML，验证 `site` 和 `tablestore` 配置，并解析站点 timezone。
- 天气层构建 Open-Meteo 请求参数，获取并解析 `minutely_15` 数据。
- 算法层基于目标时间序列、站点配置、pvlib clear-sky baseline 和天气数据生成 PV forecast。
- 持久化层负责 Tablestore 表检查、自动建表、行构造和 batch write。
- dry-run 路径只执行配置、时间窗口、天气/fixture 解析、预测和摘要输出，不初始化 Tablestore client，不加载真实凭证。
- 真实运行路径在预测完成后执行自动建表和三类数据写入。

推荐数据流：

```text
CLI
  -> Config Loader
  -> Timezone Resolver
  -> Forecast Issue Time + 96 Target Times
  -> Open-Meteo Client
  -> Weather Parser
  -> PV Forecast Service
  -> Tablestore Writer
```

## 关键约束

- 架构必须保持单电站，不引入多站点调度器。
- 不引入 FastAPI、Django、Celery、SQLAlchemy、Airflow。
- Tablestore 使用宽表模型，不使用时序模型。
- AccessKey 只由凭证加载器读取，且 dry-run 不调用凭证加载器。
- 日志只记录结构化运行信息，不记录密钥、完整环境变量或 credential CSV 内容。

## 边界情况

- Open-Meteo 失败时，天气层返回明确失败结果，算法层进入 clear-sky fallback。
- Tablestore 不可用时，真实运行抛出异常；dry-run 不应受影响。
- 表存在但 schema 不兼容时，持久化层停止写入并报告表名和不兼容原因。
- 目标时间不足 96 个时，应触发 fallback 或明确错误，不能静默输出少于 96 个 PV 点。

## 待人工确认的问题

- Phase 1 是否完全禁止真实 Open-Meteo 访问，仅通过 fixture/mock 验证 dry-run。
