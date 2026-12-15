# -*- coding: utf-8 -*-
"""Reproducible *qualitative* pre-validation using Amato et al. (2022), Experiment 1.

Author: Dr. Hakan İbrahim Tol
Code development assistance: ChatGPT, OpenAI GPT-6 (2026)

Paper: https://doi.org/10.34641/clima.2022.163 (see Figures 3 and 4)

IMPORTANT:
- With no --measured-csv, the room-temperature trajectory is a prescribed
  illustrative assumption, NOT measurements from Amato et al.
- The first-order TRV model does not reproduce electronic PI control.
- No observational error scores are reported unless measured data are supplied.
"""

import argparse
import csv
import math
from pathlib import Path

from trv import trv


def _write_csv(path, result, observed_flow=None):
    path.parent.mkdir(parents=True, exist_ok=True)
    columns = ["time_min", "room_temperature_C", "setpoint_C",
               "sensor_temperature_C", "temperature_error_K", "model_flow_kg_s"]
    if observed_flow is not None:
        columns.append("observed_flow_kg_s")
    with path.open("w", newline="", encoding="utf-8") as file:
        writer = csv.writer(file)
        writer.writerow(columns)
        for i, t in enumerate(result["time_s"]):
            record = [f"{t/60:.6f}", result["room_temperature_C"][i],
                      result["setpoint_C"][i], result["sensor_temperature_C"][i],
                      result["temperature_error_K"][i], result["mass_flow_kg_s"][i]]
            if observed_flow is not None:
                record.append(observed_flow[i])
            writer.writerow(record)


def _read_measured_csv(path):
    with path.open(newline="", encoding="utf-8-sig") as file:
        reader = csv.DictReader(file)
        expected = {"time_min", "room_temperature_C", "setpoint_C", "measured_flow_kg_s"}
        missing = expected - set(reader.fieldnames or [])
        if missing:
            raise ValueError(f"Missing columns in measured CSV: {sorted(missing)}")
        records = list(reader)
    if len(records) < 2:
        raise ValueError("Measured CSV must have at least two rows.")
    values = {key: [float(rec[key]) for rec in records] for key in expected}
    if any(not math.isfinite(v) for col in values.values() for v in col):
        raise ValueError("Measured CSV must contain finite values only.")
    timestamps = values["time_min"]
    dt_min = timestamps[1] - timestamps[0]
    if dt_min <= 0 or any(not math.isclose(timestamps[i + 1] - timestamps[i], dt_min,
                                         rel_tol=1e-5, abs_tol=1e-6)
                              for i in range(len(timestamps) - 1)):
        raise ValueError("This simple example requires regularly spaced measurements.")
    return values, dt_min * 60


def run(measured_csv=None, plot=True, output_dir="output", tau_sensor_s=600.0,
        mass_flow_max_kg_s=0.03):
    """Run scenario or compare model with an independently supplied measured CSV.

    tau_sensor_s=600 s is deliberately illustrative, NOT a Danfoss Eco 2
    experimentally identified sensor time constant.
    """
    output = Path(output_dir)
    if measured_csv is None:
        # Experimental PROTOCOL (Amato et al., Experiment 1): initial 18 C,
        # increase setpoint to 28 C for 5 hours, then restore 18 C.
        # 30 min baseline and 90 min recovery are EXAMPLE choices; the source
        # does not supply these as a standardized published test timeline.
        dt_s = 60.0
        times = list(range(421))
        room = [21.0] * len(times)  # ILLUSTRATIVE, not measured room temperatures.
        setpoints = [18.0 if t < 30 or t >= 330 else 28.0 for t in times]
        observed = None
        label = "Amato (2022) Experiment 1: qualitative protocol check (illustrative input)"
    else:
        measurements, dt_s = _read_measured_csv(Path(measured_csv))
        room = measurements["room_temperature_C"]
        setpoints = measurements["setpoint_C"]
        observed = measurements["measured_flow_kg_s"]
        label = "Amato (2022) measured-input comparison (user-supplied data)"
        if not (0 <= min(observed) <= max(observed)):
            raise ValueError("Measured flow should be nonnegative and finite.")

    result = trv(
        room_temperature_C=room,
        setpoint_C=setpoints,
        dt_s=dt_s,
        sensor="custom",  # NOT 'danfoss_redia': mechanical != electronic Eco 2.
        tau_sensor_s=tau_sensor_s,
        initial_sensor_C=room[0],
        mass_flow_max_kg_s=mass_flow_max_kg_s,
        mass_flow_min_kg_s=0.0001,
    )
    output_file = output / "amato_2022_prevalidation.csv"
    _write_csv(output_file, result, observed_flow=observed)
    print(label)
    print(f"Records: {len(room)} | Assumed tau_sensor_s: {tau_sensor_s:.1f} s")
    print(f"Model output: {output_file}")

    if observed is None:
        high_indices = [i for i, temp in enumerate(setpoints) if temp == 28.0]
        is_saturated = high_indices and all(
            math.isclose(result["mass_flow_kg_s"][i], mass_flow_max_kg_s,
                         rel_tol=1e-8, abs_tol=1e-10)
            for i in high_indices
        )
        is_closed_before = result["mass_flow_kg_s"][0] <= 0.0001 + 1e-10
        is_closed_after = result["mass_flow_kg_s"][-1] <= 0.0001 + 1e-10
        print("Qualitative consistency check with one *reported* observation:")
        print(f"  High-setpoint saturated flow: {'YES' if is_saturated else 'NO'}")
        print(f"  Low flow before/after setpoint change: {is_closed_before}/{is_closed_after}")
        print("  NO experimental measurements used; NO model accuracy statistics claimed.")
        print("  Reported pattern: Danfoss Eco 2 holds maximum flow under 28 C setpoint")
        print("  in Experiment 1 (Amato et al. 2022, Figs. 3-4).")
        print("  This agreement is limited: no measured room profile/PI dynamics.")
    else:
        errors = [p - o for p, o in zip(result["mass_flow_kg_s"], observed)]
        mae = sum(abs(v) for v in errors) / len(errors)
        rmse = math.sqrt(sum(v * v for v in errors) / len(errors))
        print(f"Observed-flow MAE: {mae:.8f} kg/s")
        print(f"Observed-flow RMSE: {rmse:.8f} kg/s")
        print("Metrics require provenance, units, matching timeline, and parameter documentation.")
        print("This comparison does not account for electronic PI/actuator dynamics.")

    if plot:
        try:
            import matplotlib.pyplot as plt
        except ImportError:
            print("Optional chart skipped (install matplotlib: pip install -r requirements.txt).")
        else:
            time_min = [t/60 for t in result["time_s"]]
            fig, axes = plt.subplots(2, 1, figsize=(10, 7), sharex=True)
            axes[0].plot(time_min, room, label="Room temperature (assumed)" if observed is None
                         else "Room temperature (measured)")
            axes[0].plot(time_min, result["sensor_temperature_C"],
                         label="Model sensor temperature")
            axes[0].step(time_min, setpoints, where="post", label="Setpoint")
            axes[0].set_ylabel("Temperature [°C]")
            axes[0].legend(loc="best")
            axes[0].grid(True, alpha=0.4)
            axes[1].plot(time_min, result["mass_flow_kg_s"], label="Model water flow")
            if observed is not None:
                axes[1].plot(time_min, observed, alpha=0.75, label="Measured water flow")
            axes[1].set_xlabel("Time relative to first sample [min]")
            axes[1].set_ylabel("Mass flow [kg/s]")
            axes[1].grid(True, alpha=0.4)
            axes[1].legend(loc="best")
            fig.suptitle(label, fontsize=11)
            fig.tight_layout()
            output.mkdir(parents=True, exist_ok=True)
            figure_path = output / "amato_2022_prevalidation.png"
            fig.savefig(figure_path, dpi=160)
            print(f"Chart: {figure_path}")
            plt.close(fig)
    return result


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--measured-csv", type=Path, default=None,
                        help="Optional user-supplied measured data: see data/README.md")
    parser.add_argument("--tau-s", type=float, default=600.0,
                        help="Assumed/calibrated sensor time constant in seconds; default illustrative 600")
    parser.add_argument("--max-flow", type=float, default=0.03,
                        help="Model maximum flow [kg/s]; not a claimed measured maximum")
    parser.add_argument("--no-plot", action="store_true", help="Suppress matplotlib plot")
    args = parser.parse_args()
    run(measured_csv=args.measured_csv, plot=not args.no_plot,
        tau_sensor_s=args.tau_s, mass_flow_max_kg_s=args.max_flow)
