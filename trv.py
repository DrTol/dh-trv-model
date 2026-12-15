# -*- coding: utf-8 -*-
"""Transient thermostatic radiator valve (TRV) model.

Author: Dr. Hakan İbrahim Tol
Code development: ChatGPT, GPT-6 (2026)

Scientific basis:
    Tol, H. İ., and Madessa, H. B. (2023),
    "Development of a white-box dynamic building thermal model
    integrated with a heating system", Journal of Building Engineering,
    68, 106038. https://doi.org/10.1016/j.jobe.2023.106038
    Equations (10)-(12), Section 2.1.3.

Related transient radiator model:
    https://github.com/DrTol/dh-transient-radiator-model

Scope: TRV sensor dynamics and prescribed valve mass-flow characteristic.
Room temperature is externally imposed. There is no hydraulic pressure/kv
solver, valve-actuator dynamics beyond the first-order approximation,
or coupled room/radiator heat balance.
"""

import math


def trv(
    room_temperature_C,
    setpoint_C=20.0,
    dt_s=60.0,
    sensor="danfoss_redia",
    initial_sensor_C=None,
    tau_sensor_s=None,
    response_time_min=None,
    assumed_response_fraction=1.0 - math.exp(-1.0),
    mass_flow_max_kg_s=0.03,
    mass_flow_min_kg_s=0.0001,
):
    """Simulate a TRV sensor and radiator water mass flow over time.

    Parameters
    ----------
    room_temperature_C : sequence of float
        Prescribed room-air temperature at each sample [degC].
        Include the initial sample at t=0. The input is held constant over
        each interval [t[j], t[j+1]) (zero-order hold).
    setpoint_C : float or sequence of float, default 20
        Required room temperature [degC]. A sequence must have the same
        length as room_temperature_C.
    dt_s : float, default 60
        Constant time increment [s], strictly positive.
    sensor : str, default 'danfoss_redia'
        Select a manufacturer-response-time reference:

        'danfoss_aero'        : Aero gas sensor, 10 min (product 015G4595)
        'danfoss_redia'       : Redia liquid sensor, 18 min (015G3398)
        'danfoss_liquid_15'   : lower end of Danfoss liquid range, 15 min
        'danfoss_liquid_22'   : upper end of Danfoss liquid range, 22 min
        'danfoss_electronic'  : generic electronic category, 1 min
        'wax_reference'       : generic wax reference, 40 min (NOT Danfoss)
        'resideo_thera6'     : Thera-6 integral sensor, 23 min
        'resideo_thera6_remote': Thera-6 remote sensor, 8 min
        'imi_heimeier_k'     : IMI Heimeier K integral sensor, 19 min
        'imi_heimeier_dx'    : IMI Heimeier DX integral sensor, 24 min
        'custom'             : requires response_time_min or tau_sensor_s

        These are manufacturer-reported RESPONSE TIMES, not proven
        first-order time constants. Especially for electronic TRVs, actual
        control/actuator dynamics can differ from this approximation.
    initial_sensor_C : float or None
        Initial sensor temperature [degC]; default = initial room temp.
    tau_sensor_s : float or None
        Calibrated first-order SENSOR time constant [s]. Overrides the
        conversion of manufacturer response time. Preferred when available.
    response_time_min : float or None
        Override the selected catalogue response time [min].
    assumed_response_fraction : float, default 1-exp(-1) = 0.6321
        Assumed fractional first-order sensor response attained after the
        quoted manufacturer response time. Only for a modelling proxy:
            tau = -60 * response_time_min / ln(1 - fraction).
        EN 215 response time is based on valve FLOW, so this fraction
        generally cannot be inferred from catalogue data alone.
        Calibrate tau_sensor_s against measured transients if possible.
    mass_flow_max_kg_s : float, default 0.03
        Upper mass-flow limit, following Tol & Madessa (2023) [kg/s].
    mass_flow_min_kg_s : float, default 0.0001
        Minimum/leakage mass flow, following Tol & Madessa (2023) [kg/s].

    Returns
    -------
    dict
        'time_s', 'room_temperature_C', 'setpoint_C', 'sensor_temperature_C',
        'temperature_error_K', 'mass_flow_kg_s', 'sensor',
        'reference_response_time_min', 'tau_sensor_s', 'response_time_source'.

    Method
    ------
    Sensor (paper Equations 10 and 11):
        tau * dT_sensor/dt = T_room - T_sensor
        T_sensor[j+1] = T_room[j]
                     + (T_sensor[j] - T_room[j]) * exp(-dt/tau)

    Flow (paper Equation 12), with dT = T_set - T_sensor [K]:
        dT <= 0 : m = 0.0001 kg/s
        dT >  0 : m = min(0.03, -0.002723*dT**2 + 0.03486*dT)

    Implementation safeguard: the original quadratic decreases after
    dT = 6.401 K and eventually turns negative for very cold rooms.
    Here dT in the quadratic is capped at its vertex and the resulting
    flow is clipped to [mass_flow_min, mass_flow_max]. This preserves the
    published function near its control range while avoiding unphysical
    flow decreases at large positive temperature errors. Hysteresis is
    neglected, as in the paper. Pressure dependence is not represented.
    """
    references = {
        "danfoss_aero": (10.0, "Danfoss Aero (015G4595)",
            "https://designcenter.danfoss.com/products/p/015G4595"),
        "danfoss_redia": (18.0, "Danfoss Redia (015G3398)",
            "https://designcenter.danfoss.com/products/climate-solutions-for-heating/radiator-thermostats/radiator-sensors/room-sensor-mtrv/all-mtrv-room-sensors/danfoss-redia-sensors/p/015G3398?tab=attribute-details"),
        "danfoss_liquid_15": (15.0, "Danfoss liquid range: lower bound",
            "https://www.danfoss.com/en-gb/products/dhs/radiator-and-room-thermostats/radiator-thermostats/radiator-thermostats-overview/"),
        "danfoss_liquid_22": (22.0, "Danfoss liquid range: upper bound",
            "https://www.danfoss.com/en-gb/products/dhs/radiator-and-room-thermostats/radiator-thermostats/radiator-thermostats-overview/"),
        "danfoss_electronic": (1.0, "Danfoss electronic category (generic)",
            "https://www.danfoss.com/en-gb/products/dhs/radiator-and-room-thermostats/radiator-thermostats/radiator-thermostats-overview/"),
        "wax_reference": (40.0, "Wax thermostat category (not sold by Danfoss)",
            "https://www.danfoss.com/en-gb/products/dhs/radiator-and-room-thermostats/radiator-thermostats/radiator-thermostats-overview/"),
        "resideo_thera6": (23.0, "Resideo Thera-6, built-in sensor",
            "https://homecomfort.resideo.com/resources/Content_Images/MOST%20Europe/Solutions/Thera-6/t3019-pd-en0h2115ge23r0520.pdf"),
        "resideo_thera6_remote": (8.0, "Resideo Thera-6, remote sensor",
            "https://homecomfort.resideo.com/resources/Content_Images/MOST%20Europe/Solutions/Thera-6/t3019-pd-en0h2115ge23r0520.pdf"),
        "imi_heimeier_k": (19.0, "IMI Heimeier K, integral sensor",
            "https://assets.imi-hydronic.com/Documents/Documents/Certifikat/Certificate_TRV_China.pdf"),
        "imi_heimeier_dx": (24.0, "IMI Heimeier DX, integral sensor",
            "https://assets.imi-hydronic.com/Documents/Documents/Certifikat/Certificate_TRV_China.pdf"),
    }

    if not (math.isfinite(dt_s) and dt_s > 0):
        raise ValueError("dt_s must be a positive finite number.")
    if not (math.isfinite(mass_flow_min_kg_s)
            and math.isfinite(mass_flow_max_kg_s)
            and 0 <= mass_flow_min_kg_s <= mass_flow_max_kg_s):
        raise ValueError("Require 0 <= minimum mass flow <= maximum mass flow.")
    if not (0 < assumed_response_fraction < 1):
        raise ValueError("assumed_response_fraction must be between 0 and 1.")

    temperatures = [float(value) for value in room_temperature_C]
    if not temperatures or any(not math.isfinite(x) for x in temperatures):
        raise ValueError("room_temperature_C must contain finite values.")
    n = len(temperatures)
    if isinstance(setpoint_C, (int, float)):
        setpoints = [float(setpoint_C)] * n
    else:
        setpoints = [float(value) for value in setpoint_C]
    if len(setpoints) != n or any(not math.isfinite(x) for x in setpoints):
        raise ValueError("setpoint_C must be finite and have matching length.")

    if sensor == "custom":
        if tau_sensor_s is None and response_time_min is None:
            raise ValueError("For sensor='custom', provide tau_sensor_s or response_time_min.")
        quoted_time, label, source = None, "Custom sensor", "User-provided"
    else:
        if sensor not in references:
            raise ValueError(f"Unknown sensor {sensor!r}. Options: {', '.join(references)}; custom")
        quoted_time, label, source = references[sensor]

    if response_time_min is not None:
        quoted_time = float(response_time_min)
    if quoted_time is not None and (not math.isfinite(quoted_time) or quoted_time <= 0):
        raise ValueError("response_time_min must be a positive finite number.")

    if tau_sensor_s is not None:
        tau = float(tau_sensor_s)
    else:
        tau = -60.0 * quoted_time / math.log1p(-assumed_response_fraction)
    if not math.isfinite(tau) or tau <= 0:
        raise ValueError("tau_sensor_s must be a positive finite number.")

    sensor_initial = temperatures[0] if initial_sensor_C is None else float(initial_sensor_C)
    if not math.isfinite(sensor_initial):
        raise ValueError("initial_sensor_C must be finite.")

    # The quadratic reaches its maximum at dT = -b/(2*a).
    a, b = -0.002723, 0.03486
    vertex_error_K = -b / (2.0 * a)

    def flow_from_error(error_K):
        if error_K <= 0:
            return mass_flow_min_kg_s
        error_K = min(error_K, vertex_error_K)
        original_polynomial = a * error_K**2 + b * error_K
        return max(mass_flow_min_kg_s,
                   min(mass_flow_max_kg_s, original_polynomial))

    sensor_history = [sensor_initial]
    decay = math.exp(-dt_s / tau)  # Exact ZOH integration; no Euler stability limit.
    for j in range(n - 1):
        next_sensor = temperatures[j] + (sensor_history[-1] - temperatures[j]) * decay
        sensor_history.append(next_sensor)

    error_history = [setpoints[j] - sensor_history[j] for j in range(n)]
    flow_history = [flow_from_error(error) for error in error_history]

    return {
        "time_s": [j * dt_s for j in range(n)],
        "room_temperature_C": temperatures,
        "setpoint_C": setpoints,
        "sensor_temperature_C": sensor_history,
        "temperature_error_K": error_history,
        "mass_flow_kg_s": flow_history,
        "sensor": label,
        "reference_response_time_min": quoted_time,
        "tau_sensor_s": tau,
        "response_time_source": source,
    }
