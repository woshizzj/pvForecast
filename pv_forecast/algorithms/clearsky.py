"""pvlib clear-sky and POA baseline calculations."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime

import pandas as pd
import pvlib

from pv_forecast.models.site_config import SiteConfig


@dataclass(frozen=True)
class ClearSkyPoint:
    """Clear-sky baseline for one target time."""

    target_index: int
    target_time: datetime
    solar_elevation: float
    clear_sky_ghi_wm2: float
    clear_sky_poa_wm2: float
    clear_sky_power_kw: float


class ClearSkyCalculator:
    """Calculate clear-sky PV baseline using pvlib."""

    def calculate(
        self,
        site: SiteConfig,
        target_times: list[datetime],
        timezone_name: str,
    ) -> list[ClearSkyPoint]:
        """Calculate clear-sky irradiance and power for each target time."""

        times = pd.DatetimeIndex(target_times)
        location = pvlib.location.Location(
            latitude=site.latitude,
            longitude=site.longitude,
            tz=timezone_name,
        )
        solar_position = location.get_solarposition(times)
        clear_sky = location.get_clearsky(times, model="ineichen")
        poa = pvlib.irradiance.get_total_irradiance(
            surface_tilt=site.panel_tilt_degree,
            surface_azimuth=site.panel_azimuth_compass_degree,
            dni=clear_sky["dni"],
            ghi=clear_sky["ghi"],
            dhi=clear_sky["dhi"],
            solar_zenith=solar_position["apparent_zenith"],
            solar_azimuth=solar_position["azimuth"],
        )

        results: list[ClearSkyPoint] = []
        for index, target_time in enumerate(target_times):
            clear_sky_ghi = max(0.0, float(clear_sky["ghi"].iloc[index]))
            clear_sky_poa = max(0.0, float(poa["poa_global"].iloc[index]))
            clear_sky_power = site.pv_capacity_kwp * clear_sky_poa / 1000.0
            solar_elevation = 90.0 - float(solar_position["apparent_zenith"].iloc[index])
            results.append(
                ClearSkyPoint(
                    target_index=index,
                    target_time=target_time,
                    solar_elevation=solar_elevation,
                    clear_sky_ghi_wm2=clear_sky_ghi,
                    clear_sky_poa_wm2=clear_sky_poa,
                    clear_sky_power_kw=clear_sky_power,
                )
            )

        return results
