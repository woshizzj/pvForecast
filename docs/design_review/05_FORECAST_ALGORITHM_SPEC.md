# 05 Forecast Algorithm Spec

## 设计目标

定义 PV 预测 MVP 的算法公式、天气因子、温度因子和边界约束，保证预测点数量、物理边界和异常数据处理一致。

## 具体方案

MVP 公式：

```text
forecast_power_kw =
  clear_sky_power_kw
  * weather_factor
  * temperature_factor
  * system_derate_factor
  * site_factor
```

clear-sky baseline：

```text
clear_sky_power_kw = pv_capacity_kwp * clear_sky_poa_wm2 / 1000
```

使用 pvlib 计算：

- solar position
- clear-sky irradiance
- POA irradiance
- clear-sky PV power baseline

天气因子优先级：

1. `global_tilted_irradiance_instant`
2. `global_tilted_irradiance`
3. `shortwave_radiation`
4. `cloud_cover`
5. fallback `1.0`

温度因子：

```text
temperature_factor = 1 - 0.004 * max(0, temperature_2m_c - 25)
temperature_factor is clamped to [0.85, 1.05]
```

## 关键约束

- `is_day == 0` 时预测功率必须为 0。
- `solar_elevation <= 0` 时预测功率必须为 0。
- `clear_sky_poa_wm2 <= 0` 时预测功率必须为 0。
- `forecast_power_kw >= 0`。
- `forecast_power_kw <= inverter_rated_power_kw`；若 inverter 缺失，则用 `pv_capacity_kwp` 封顶。
- 15 分钟粒度下 `forecast_energy_kwh = forecast_power_kw * 0.25`。
- 不实现 module temperature modeling，只使用 air temperature approximation。
- 不做历史 PV 校正，不做机器学习。

## 边界情况

- 缺失天气数值字段不写入、不参与计算；不使用 `-999999` sentinel。
- `temperature_2m` 缺失时，`temperature_factor=1.0`。
- `is_day` 缺失时，不得当作夜间；夜间判断使用 pvlib `solar_elevation <= 0`。
- `weather_code` 缺失时不影响预测。
- Open-Meteo 完全失败或 weather factor 无可用天气字段时，使用 clear-sky fallback；完全失败时 `weather_factor=1.0`、`temperature_factor=1.0`、`confidence_score=0.30`。
- 如果 Open-Meteo 成功且 GTI/GTI instant、temperature、is_day 均可用，`confidence_score=0.90`。
- 如果 Open-Meteo 成功但 GTI 缺失，并使用 `shortwave_radiation` 或 `cloud_cover` 降级，使用较低 confidence score。

## 待人工确认的问题

无
