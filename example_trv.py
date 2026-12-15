# -*- coding: utf-8 -*-
"""Example: transient TRV sensor and mass-flow response to a room-temperature step.

Author: Dr. Hakan İbrahim Tol
Code development assistance: ChatGPT, OpenAI GPT-6 (2026)
Related radiator model: https://github.com/DrTol/dh-transient-radiator-model
"""

import csv
from pathlib import Path

from trv import trv


# -------------------------- USER INPUTS -----------------------------
dt_s = 60.0                       # Numerical sample interval [s]
simulation_duration_min = 120     # Total simulation time [min]
setpoint_C = 20.0                 # Room-temperature setpoint [°C]
sensor = "danfoss_redia"           # See REFERENCES.md for other profiles
mass_flow_max_kg_s = 0.03         # Published example max flow [kg/s]
mass_flow_min_kg_s = 0.0001       # Published example minimum [kg/s]

# Demonstration: prescribed room temperature changes from 18 to 22 °C
# at 30 min. This is ILLUSTRATIVE, NOT an experimental room trajectory.
time_min = [j * dt_s / 60.0 for j in range(
    round(simulation_duration_min * 60.0 / dt_s) + 1)]
room_temperature_C = [18.0 if t < 30.0 else 22.0 for t in time_min]

# ----------------------- ENTIRE TRV MODEL ---------------------------
result = trv(
    room_temperature_C=room_temperature_C,
    setpoint_C=setpoint_C,
    dt_s=dt_s,
    sensor=sensor,
    initial_sensor_C=18.0,
    mass_flow_max_kg_s=mass_flow_max_kg_s,
    mass_flow_min_kg_s=mass_flow_min_kg_s,
    # tau_sensor_s=900.0,     # Optional calibrated sensor time constant [s]
)

print(f"Sensor: {result['sensor']}")
print(f"Manufacturer response time: {result['reference_response_time_min']} min")
print(f"Model sensor time constant (PROXY): {result['tau_sensor_s']:.1f} s")
print(f"Manufacturer source: {result['response_time_source']}")
print("Time [min] | Room [°C] | Sensor [°C] | Flow [kg/s]")
for j in range(0, len(time_min), 15):
    print(f"{time_min[j]:10.0f} | {result['room_temperature_C'][j]:9.2f} | "
          f"{result['sensor_temperature_C'][j]:11.2f} | "
          f"{result['mass_flow_kg_s'][j]:11.6f}")

# -------------------------- SAVE RESULTS ---------------------------
output_dir = Path("output")
output_dir.mkdir(parents=True, exist_ok=True)
csv_file = output_dir / "example_trv.csv"
with csv_file.open("w", newline="", encoding="utf-8") as file:
    writer = csv.writer(file)
    writer.writerow(["time_min", "room_temperature_C", "setpoint_C",
                     "sensor_temperature_C", "mass_flow_kg_s"])
    for i, t in enumerate(time_min):
        writer.writerow([t, result["room_temperature_C"][i],
                         result["setpoint_C"][i],
                         result["sensor_temperature_C"][i],
                         result["mass_flow_kg_s"][i]])
print(f"Saved CSV: {csv_file}")

# ------------------------- OPTIONAL PLOTS --------------------------
try:
    import matplotlib.pyplot as plt
except ImportError:
    print("Optional chart skipped. For plots: pip install -r requirements.txt")
else:
    fig, axes = plt.subplots(2, 1, figsize=(9, 7), sharex=True)
    axes[0].plot(time_min, result["room_temperature_C"], label="Room temperature")
    axes[0].plot(time_min, result["sensor_temperature_C"], label="TRV sensor")
    axes[0].plot(time_min, result["setpoint_C"], "--", label="Setpoint")
    axes[0].set_ylabel("Temperature [°C]")
    axes[0].grid(True, alpha=0.4)
    axes[0].legend()

    axes[1].plot(time_min, result["mass_flow_kg_s"], label="Model water flow")
    axes[1].set_xlabel("Time [min]")
    axes[1].set_ylabel("Mass flow [kg/s]")
    axes[1].grid(True, alpha=0.4)
    axes[1].legend()
    fig.suptitle(f"TRV illustrative room-temperature step: {result['sensor']}")
    fig.tight_layout()
    chart_path = output_dir / "example_trv.png"
    fig.savefig(chart_path, dpi=160)
    print(f"Saved chart: {chart_path}")
    # Show interactive plots on desktop; skip in a headless environment.
    if plt.get_backend().lower() not in {"agg", "pdf", "svg", "ps", "cairo"}:
        plt.show()
    plt.close(fig)
