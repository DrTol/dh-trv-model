# Experimental data: Amato et al. (2022)

**No raw experimental measurements are distributed with this repository.**

Amato et al., *Laboratory test of commercial smart radiator thermostats when used for load shifting*, CLIMA 2022, https://doi.org/10.34641/clima.2022.163, Section 6, state that the study data are available **upon request** from Virginia Amato (viam@cae.au.dk).

The default `prevalidation_amato_2022.py` runs with **assumed**, constant 21 °C indoor air temperature. It tests a **published qualitative observation** (sustained maximum radiator water flow during the 28 °C setpoint period of Experiment 1) and does not compute error scores against experiments.

## To compare with measured data later

Obtain the original experimental dataset (or document any figure digitization transparently). Prepare an evenly spaced UTF-8 CSV with column headers:

```csv
time_min,room_temperature_C,setpoint_C,measured_flow_kg_s
```

Each row must contain all four numeric quantities. The first column is elapsed minutes; samples must be equally spaced. `room_temperature_C` should be the air temperature chosen as the model boundary condition, with sensor position documented. `measured_flow_kg_s` must be a **mass flow**, not water volume flow.

For data originally in litres/hour, convert to kg/s using the measured/assumed density:

`mass_flow_kg_s = volume_flow_L_h * density_kg_m3 / 3_600_000`

If a measured TRV internal sensor temperature is available, retain it in your original source data; the simple comparison script currently calculates flow errors only. Matching calibration and validation measurements should not be conflated.

Example invocation:

```bash
python prevalidation_amato_2022.py --measured-csv data/amato_experiment1.csv --tau-s 600 --max-flow 0.03
```

`600 s` and `0.03 kg/s` in this example are **user-provided modelling assumptions**, not identified parameters for Danfoss Eco 2. Use real experimental calibration values when known. Do not upload unpublished data without checking permission and the data licence.
