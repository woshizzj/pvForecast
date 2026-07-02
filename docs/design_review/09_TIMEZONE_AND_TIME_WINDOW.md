# 09 Timezone And Time Window

## 设计目标

定义 timezone 解析、forecast issue time、target time window 和 96 个 15 分钟预测点的生成规则。

## 具体方案

- 程序启动时记录 `forecast_issue_time`，使用 timezone-aware datetime。
- 保存 issue time 的 ISO datetime string 和 UTC epoch milliseconds。
- `timezone="auto"` 时，通过经纬度自动识别 IANA timezone。
- 当前站点坐标 `-35.0847036, 138.5910657` 应识别为 `Australia/Adelaide`。
- forecast window 归一化到下一个 15 分钟边界。
- 使用 Open-Meteo 返回的 target times，筛选 forecast window 内前 96 个点。
- fallback 或 fixture 路径也必须生成 96 个目标时间，间隔 15 分钟。

## 关键约束

- 全链路使用 timezone-aware datetime，不使用硬编码 UTC offset。
- 存储时同时保留 ISO 字符串和 UTC epoch milliseconds。
- 所有 target times 必须相隔 15 分钟。
- 预测覆盖未来 24 小时，总计 96 点。
- `horizon_minutes` 根据 `target_time - forecast_issue_time` 或规范化 issue/window 规则计算，需保持一致。

## 边界情况

- 夏令时切换日必须依赖 IANA timezone 规则，不手写 offset。
- 如果 Open-Meteo 返回 timezone-naive 字符串，应按请求 timezone 解释并转成 timezone-aware。
- 如果返回点数超过 96，取 window 内前 96 个。
- 如果返回点数不足 96，当前建议视为 Open-Meteo 失败并进入 fallback。

## 待人工确认的问题

- `horizon_minutes` 是否以原始 `forecast_issue_time` 为基准，还是以向上取整后的 forecast window start 为基准；建议以原始 issue time 为基准。
