# Transient Thermostatic Radiator Valve (TRV) Model in Python

**A small, standalone, physics-based TRV model for hydronic radiator and district-heating studies.** It predicts first-order temperature-sensor response and the resulting radiator water mass-flow command from a prescribed room-temperature and setpoint history. The model is **not** a radiator or room thermal simulation, and does not include pressure-dependent valve hydraulics or electronic PI/motor control.

**Author:** Dr. Hakan İbrahim Tol  
**Code development assistance:** ChatGPT, OpenAI GPT-6 (2026)  
**Release:** v1.0.0 (15 December 2026)  
**Licence:** MIT (proposed; owner should review before public release)

The methodology follows **Equations (10)–(12)** in Tol and Madessa (2023): [DOI](https://doi.org/10.1016/j.jobe.2023.106038).

> **Scientific status:** Numerical implementation checked with automated tests. Amato et al. (2022) [DOI](https://doi.org/10.34641/clima.2022.163) provides an **initial qualitative experimental pre-validation of a reported high-setpoint saturation pattern**, not quantitative validation. The raw experimental dataset is not included or claimed to have been used.

## Get started in one minute

Requires **Python 3.10+**. The core model needs **no third-party packages**.

```bash
# From inside the downloaded/unzipped folder:
python example_trv.py
python prevalidation_amato_2022.py --no-plot
python -m unittest discover -s tests -v
```

For plots (optional):

```bash
python -m pip install -r requirements.txt
python example_trv.py
python prevalidation_amato_2022.py
```

Both scripts store a CSV in `output/`. With Matplotlib installed they also save PNG plots. The output directory is ignored by Git. Two representative **illustrative** PNGs are also included under `figures/` for the public README.

## Use the function in your own model

```python
from trv import trv

# 2 hours sampled every minute: room temperature 18 C, then 22 C.
dt_s = 60.0
time_min = list(range(121))
room = [18.0 if t < 30 else 22.0 for t in time_min]

result = trv(
    room_temperature_C=room,
    setpoint_C=20.0,            # scalar or an array with the same length
    dt_s=dt_s,
    sensor="danfoss_redia",     # select from documented catalogue
    initial_sensor_C=18.0,
    mass_flow_max_kg_s=0.03,
    mass_flow_min_kg_s=0.0001,
)

print(result["mass_flow_kg_s"][:5])
print("Time constant [s]:", result["tau_sensor_s"])
```

![Illustrative TRV temperature and flow response](figures/example_trv.png)

*Illustrative response to a prescribed room-temperature step; not experimental measurements.*

`trv()` does **all** model calculations and returns a dictionary with time [s], room temperature [°C], setpoint [°C], sensor temperature [°C], setpoint-sensor temperature error [K], mass flow [kg/s], and response-time provenance.

For a calibrated sensor, override the approximate catalogue-to-sensor conversion explicitly:

```python
result = trv(room_temperature_C=room, setpoint_C=20.0,
             sensor="custom", tau_sensor_s=900.0, dt_s=60.0)
```

See `REFERENCES.md` for the manufacturer selection keys and their data sources.

## Mathematical model

**Sensor dynamics (Eq. 10):**

```text
tau_sensor * dT_sensor/dt = T_room - T_sensor
```

**Exact zero-order-hold update (Eq. 11):**

```text
T_sensor[j+1] = T_room[j] + (T_sensor[j] - T_room[j]) * exp(-dt / tau_sensor)
```

**Water mass flow (Eq. 12), with error = setpoint - sensor [K]:**

```text
if error <= 0: m_flow = 0.0001 [kg/s]
if error >  0: m_flow = min(0.03, -0.002723*error**2 + 0.03486*error)
```

The implementation adds a **documented safeguard**: the input to the quadratic is capped at its maximum vertex (~6.40 K) and the mass flow is clipped to the selected minimum and maximum. Without this, the printed quadratic eventually decreases to negative flows for large positive temperature errors. This correction is intended for numerical robustness, **not** a revised experimentally validated TRV control law.

**Input time convention:** `room_temperature_C[j]` is held over `[t[j], t[j+1])`, and the setpoint at `t[j]` sets the flow **at that sample**. Thus, changes in setpoint can change the prescribed water flow instantaneously even when the sensor has thermal inertia. No actuator response has been implemented.

## Manufacturer response times are not sensor time constants

The catalogue contains Danfoss Aero, Danfoss Redia, Danfoss category-level liquid, electronic and wax references, Resideo Thera-6, and IMI Heimeier K/DX. These times are manufacturer-reported response/closing times. Without a fitted `tau_sensor_s`, a first-order **63.2% response-time equivalence is assumed** to obtain a provisional time constant. EN 215 response-time definitions involve valve behaviour and do **not** establish such a conversion for the internal thermal sensor. A manufacturer profile changes only the **time constant proxy**, not the quadratic flow coefficients. The latter are from the referenced 2023 paper.

**Do not interpret `danfoss_electronic` (generic category) as a calibrated Danfoss Eco 2 model.**

## Qualitative pre-validation: Amato et al. (2022)

The open paper reports a laboratory test of **Danfoss Eco 2, Eurotronic Spirit Z-Wave Plus and MClimate Vicki**; each uses an electronic controller. Its **Experiment 1** increases the setpoint to 28 °C for five hours, then restores the initial setpoint. For **Danfoss Eco 2**, Figures 3 and 4 report that radiator flow increased to the maximum and stayed there until the setpoint decreased.

Run:

```bash
python prevalidation_amato_2022.py
```

The default script illustrates this **setpoint protocol** using **assumed constant 21 °C room temperature**, assumed 600 s sensor time constant, assumed 0.03 kg/s maximum flow, plus a 30-minute baseline and 90-minute recovery chosen for plotting. None of those assumptions represent measured Amato time-series inputs or a fitted Danfoss Eco 2 parameter. The resulting high-demand flow saturation is **qualitatively consistent** with one pattern reported in the paper. It provides *no RMSE/MAE against observed trajectories*.

![Amato Experiment 1 qualitative protocol with assumed room temperature](figures/amato_2022_qualitative.png)

*Literature-informed qualitative protocol check using assumed boundary conditions; not a plot of Amato et al. measurements.*

Once source measurements are acquired from the authors, run the same script with `--measured-csv` to compare observed and predicted water flow, following the data format in [`data/README.md`](data/README.md). Only then should a quantitative fit or errors be reported. The paper says its data may be requested from corresponding author Virginia Amato, viam@cae.au.dk. No experimental raw data or figures are redistributed here.

### Limitations and planned research

1. **Sensor:** first-order lumped model; proxy `tau` not equivalent by definition to manufacturer EN 215 response time.
2. **Hydraulic characteristic:** a single quadratic relation; no differential-pressure dependence, valve presetting, manufacturer Kv curves or hysteresis.
3. **Electronic products:** no PI controller, valve motor motion, quantization or wireless updates; Amato et al. therefore provides **partial qualitative** evidence only.
4. **Building heat balance:** room temperature is input, not a result; radiator outlet temperature and heat output are not calculated.
5. **Next experimental work:** obtain raw Amato time series (measured flow, room and internal sensor temperature), determine/identify parameters, use independent time periods for prediction, and report plots and MAE/RMSE with data provenance. Mechanical TRV response tests are a separate future study.

## Project contents

```text
dh-trv-model/
├── trv.py                         # One function: complete TRV calculation
├── example_trv.py                 # Standalone example
├── prevalidation_amato_2022.py    # Qualitative check; optional measured-data mode
├── tests/test_trv.py              # Numerical verification tests (unittest)
├── data/README.md                 # Data requirements and units
├── figures/                       # Illustrative example images
├── REFERENCES.md                  # Paper & manufacturer parameter provenance
├── CITATION.cff                   # GitHub citation metadata
├── requirements.txt               # Optional plots only
├── LICENSE                        # Proposed MIT license
└── .github/workflows/tests.yml    # GitHub Actions
```

## Relationship to the radiator model

The TRV is **deliberately standalone**. For future coupling, pass `result["mass_flow_kg_s"][j]` to the radiator model at each step, while a building thermal model supplies room temperature for the next step. This will require aligning the radiator's time integration and providing a hydraulic context to ensure feasible water flow. The complementary project is:

**[Transient Hydronic Radiator Thermal Model](https://github.com/DrTol/dh-transient-radiator-model)**.

No numerical or physical coupling has been implemented in this release.

## Citation

Please cite **Tol and Madessa (2023)** for the mathematical model and **Amato et al. (2022)** only when referring to the qualitative benchmark. GitHub users can also use `CITATION.cff` for software attribution. The repository code is released under the proposed MIT licence; the two cited papers are independent publications.

## Contributions

Scientific authorship and research direction: **Dr. Hakan İbrahim Tol**. Code development assistance: **ChatGPT, GPT-6 (2026)**.
