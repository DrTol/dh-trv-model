# Transient Thermostatic Radiator Valve (TRV) Model in Python

**Open-source, physics-based transient model of thermostatic radiator valve (TRV) sensor dynamics and hydronic radiator water-flow regulation.** Designed for research in **district heating, hydronic heating systems, building thermal simulation, radiator control, low-temperature heating and demand response**.

[![Zenodo DOI: 10.5281/zenodo.25229545](https://zenodo.org/badge/DOI/10.5281/zenodo.25229545.svg)](https://doi.org/10.5281/zenodo.25229545)

**Software release:** [v1.0.0](https://github.com/DrTol/dh-trv-model/releases/tag/v1.0.0) · **Version DOI:** [10.5281/zenodo.25229545](https://doi.org/10.5281/zenodo.25229545)  
**Scientific author and project lead:** Dr. Hakan İbrahim Tol  
**Code development:** ChatGPT (OpenAI, GPT-6, 2026), under the author's scientific direction  
**Implementation:** Python 3.10+; core model uses the standard library only  
**Licence:** MIT ([LICENSE](LICENSE))  
**Development status:** Numerically tested; **qualitative experimental pre-validation only**, not yet quantitatively calibrated or validated.

> **Scientific attribution:** The TRV modelling approach was adopted from **Xu, Fu and Di (2008)**, *Dynamic simulation of space heating systems with radiators controlled by TRVs in buildings*, *Energy and Buildings*, 40, 1755–1764, [doi:10.1016/j.enbuild.2008.03.004](https://doi.org/10.1016/j.enbuild.2008.03.004). The implementation presented here follows the corresponding equations as documented in **Tol and Madessa (2023), Section 2.1.3, Equations (10)–(12)**, [doi:10.1016/j.jobe.2023.106038](https://doi.org/10.1016/j.jobe.2023.106038). This repository does **not** claim a new underlying TRV physical formulation.

## Contents

1. [Why this model?](#1-why-this-model)
2. [Quick start](#2-quick-start)
3. [Mathematical formulation](#3-mathematical-formulation)
4. [Manufacturer TRV response-time catalogue](#4-manufacturer-trv-response-time-catalogue)
5. [Inputs, outputs and Python integration](#5-inputs-outputs-and-python-integration)
6. [Experimental pre-validation: Amato et al. (2022)](#6-experimental-pre-validation-amato-et-al-2022)
7. [Verification, assumptions and limitations](#7-verification-assumptions-and-limitations)
8. [Repository layout and reproducibility](#8-repository-layout-and-reproducibility)
9. [Related transient radiator model](#9-related-transient-radiator-model)
10. [Scientific references and citation](#10-scientific-references-and-citation)
11. [Acknowledgements and dedication](#11-acknowledgements-and-dedication)
12. [Licence](#12-licence)

## 1. Why this model?

A thermostatic radiator valve regulates hot-water flow through a radiator in response to the difference between the selected room-temperature setpoint and the temperature sensed by its thermostatic head. The thermal inertia of a conventional sensor introduces a delay between changes in room temperature and the sensor's response.

Representing this transient behaviour is relevant when investigating:

- radiator flow variation under changing room loads and thermostat setpoints;
- low-temperature district-heating operation, return-temperature management and peak-demand conditions;
- building thermal inertia, intermittent heating, night setback and demand response;
- interactions between radiator regulation and room or network simulations.

The standalone function `trv()` calculates the sensor-temperature trajectory and a **prescribed water mass-flow characteristic** over a user-supplied time series. Room temperature is an **input**. The calculated flow should not be mistaken for a pressure-dependent hydraulic solution.

**Scope:** TRV sensor dynamics plus simplified setpoint-to-flow regulation. This is **not** a radiator thermal model, a building model, a network hydraulic solver or a product-specific electronic thermostat controller.

## 2. Quick start

Download or clone this repository, then run in its root directory:

~~~bash
python example_trv.py
python prevalidation_amato_2022.py --no-plot
python -m unittest discover -s tests -v
~~~

The core calculation requires **no external Python packages**. To enable the example plots:

~~~bash
python -m pip install -r requirements.txt
python example_trv.py
python prevalidation_amato_2022.py
~~~

These scripts export CSV outputs into `output/`. When Matplotlib is available, they also export PNG figures. The `output/` directory is excluded from Git tracking.

### Minimal Python example

~~~python
from trv import trv

# One-minute samples over two hours.
time_min = list(range(121))
room_temperature = [18.0 if minute < 30 else 22.0
                    for minute in time_min]

result = trv(
    room_temperature_C=room_temperature,
    setpoint_C=20.0,
    dt_s=60.0,
    sensor="danfoss_redia",
    initial_sensor_C=18.0,
    mass_flow_max_kg_s=0.03,
    mass_flow_min_kg_s=0.0001,
)

print("Selected sensor:", result["sensor"])
print("Model time constant [s]:", result["tau_sensor_s"])
print("Last sensor temperature [°C]:",
      result["sensor_temperature_C"][-1])
print("Last water mass flow [kg/s]:",
      result["mass_flow_kg_s"][-1])
~~~

![Illustrative TRV sensor-temperature and mass-flow response](figures/example_trv.png)

*Model-generated response to an assumed room-temperature step. This figure does not contain experimental measurements.*

## 3. Mathematical formulation

The formulation is grounded in the TRV approach of **Xu, Fu and Di (2008)**, subsequently incorporated into the integrated white-box building and radiator formulation of **Tol and Madessa (2023)**. The equation numbering below corresponds to Tol and Madessa (2023), Section 2.1.3.

### 3.1 Sensor thermal dynamics: Equation (10)

The TRV sensor is approximated as a first-order lumped system:

$$
\boxed{\tau_{\mathrm{sen}}\frac{dT_{\mathrm{sen}}}{dt}
= T_{\mathrm{in}}-T_{\mathrm{sen}}}
\tag{10}
$$

Here, $T_{\mathrm{in}}$ is indoor/room air temperature [°C], $T_{\mathrm{sen}}$ is the thermostat sensor temperature [°C], and $\tau_{\mathrm{sen}}$ is the **first-order sensor time constant** [s]. The sensor responds progressively rather than instantaneously to a change in room temperature.

### 3.2 Exact discrete-time solution: Equation (11)

Assuming room temperature is constant during each numerical time interval $\Delta t$, integration gives:

$$
\boxed{
T_{\mathrm{sen}}^{j+1}
= e^{-\Delta t/\tau_{\mathrm{sen}}}T_{\mathrm{sen}}^j
+\left(1-e^{-\Delta t/\tau_{\mathrm{sen}}}\right)T_{\mathrm{in}}^j
}
\tag{11}
$$

This is an **exact zero-order-hold update** for the first-order sensor equation. It avoids the numerical stability restriction associated with explicit Euler integration of this subsystem. It does **not** eliminate errors resulting from an inadequately sampled input temperature trajectory.

The model assumes `room_temperature_C[j]` acts over the interval from sample $j$ to $j+1$. The user specifies an initial sensor temperature, or the function defaults to the first room-temperature sample.

### 3.3 Temperature error and mass-flow regulation: Equation (12)

The instantaneous control error is

$$
\boxed{\Delta T^j=T_{\mathrm{set}}^j-T_{\mathrm{sen}}^j}
$$

where $T_{\mathrm{set}}$ is the selected temperature setpoint [°C]. Following the piecewise quadratic relation reported in Tol and Madessa (2023):

$$
\boxed{
\dot m_w^j =
\begin{cases}
\min\left(0.03,\;-0.002723(\Delta T^j)^2
+0.03486\Delta T^j\right), & \Delta T^j>0,\\[4pt]
0.0001, & \Delta T^j\leq0
\end{cases}
}
\tag{12}
$$

Here, $\dot m_w$ is the radiator water mass-flow rate [kg/s]. The coefficients and the nominal flow limits belong to this **published example characteristic**, not to the named Danfoss, Resideo or IMI products. They are **not universal manufacturer $K_v$ curves**.

**Implementation safeguard, separate from the published equation:** The quadratic reaches its vertex at approximately $\Delta T=6.401$ K and subsequently decreases, becoming nonphysical for sufficiently large positive errors. In `trv.py`, its argument is capped at this vertex and the resulting flow is bounded by the user-selected minimum and maximum. This safeguard preserves a monotonic opening response but is **an implementation choice, not a new experimentally established valve characteristic**.

The flow characteristic is evaluated at each sample using the current setpoint and modelled sensor temperature. Consequently, a setpoint step can cause an **instantaneous computed mass-flow change**; additional actuator, motor, hydraulic and electronic-control dynamics are not included.

### 3.4 Manufacturer response time versus sensor time constant

A manufacturer-stated **response time** or **closing time** must not automatically be equated to the sensor time constant $\tau_{\mathrm{sen}}$. These quantities can refer to measured valve movement or water-flow response, and the definitions depend on the relevant product tests (including EN 215).

If no calibrated `tau_sensor_s` is supplied, the function uses a **transparent modelling proxy**: it assumes the quoted response time corresponds to a chosen fraction $f$ of an ideal first-order sensor response,

$$
\boxed{
\tau_{\mathrm{sen}}=-\frac{60\,t_{\mathrm{response,min}}}{\ln(1-f)}
}
$$

where $t_{\mathrm{response,min}}$ is the catalogue time in minutes. The default $\;f=1-e^{-1}\approx0.6321\;$ gives a numerical time constant equal to the selected response time converted to seconds. **This equality is assumed, not independently demonstrated for those products.**

For measured or calibrated dynamics, explicitly specify `tau_sensor_s`:

~~~python
result = trv(
    room_temperature_C=room_temperature,
    setpoint_C=20.0,
    dt_s=60.0,
    sensor="custom",
    tau_sensor_s=900.0,  # independently calibrated 15-minute time constant
)
~~~

Xu, Fu and Di (2008) report using a **10-minute TRV time constant** in their study. This should be interpreted as a parameter used in that research context, **not** as a universal response constant for every mechanical TRV.

## 4. Manufacturer TRV response-time catalogue

The implementation offers selectable **manufacturer reference profiles** for ease of sensitivity analysis. These values represent manufacturer-published **response or closing times**, not independently fitted values of $\tau_{\mathrm{sen}}$. Selecting a profile changes the provisional sensor dynamics; it does **not** change the quadratic flow coefficients.

### 4.1 Danfoss

| `sensor` selection | TRV product or category | Type | Published response time | Online source |
| --- | --- | --- | ---: | --- |
| `danfoss_aero` | **Danfoss Aero**, product 015G4595 | Gas-filled, built-in sensor | **10 min** | [Danfoss product page](https://designcenter.danfoss.com/products/p/015G4595) |
| `danfoss_redia` | **Danfoss Redia**, product 015G3398 | Liquid-filled, built-in sensor | **18 min** | [Danfoss product page](https://designcenter.danfoss.com/products/climate-solutions-for-heating/radiator-thermostats/radiator-sensors/room-sensor-mtrv/all-mtrv-room-sensors/danfoss-redia-sensors/p/015G3398?tab=attribute-details) |
| `danfoss_liquid_15` | Danfoss liquid-filled category, lower range | **Generic class bound**, not a specific model | **15 min** | [Danfoss response-time overview](https://www.danfoss.com/en-gb/products/dhs/radiator-and-room-thermostats/radiator-thermostats/radiator-thermostats-overview/) |
| `danfoss_liquid_22` | Danfoss liquid-filled category, upper range | **Generic class bound**, not a specific model | **22 min** | [Danfoss response-time overview](https://www.danfoss.com/en-gb/products/dhs/radiator-and-room-thermostats/radiator-thermostats/radiator-thermostats-overview/) |
| `danfoss_electronic` | Danfoss electronic thermostat category | **Generic category**, not an Eco 2 calibration | **1 min** | [Danfoss response-time overview](https://www.danfoss.com/en-gb/products/dhs/radiator-and-room-thermostats/radiator-thermostats/radiator-thermostats-overview/) |

**Important:** The `danfoss_electronic` entry should **not** be interpreted as a validated model of the **Danfoss Eco 2** thermostat tested by Amato et al. (2022).

### 4.2 Resideo / Honeywell Home

| `sensor` selection | TRV model | Sensor configuration | Published EN 215 response time Z | Online source |
| --- | --- | --- | ---: | --- |
| `resideo_thera6` | **Thera-6 T3019** | Built-in sensor | **23 min** | [Resideo T3019 datasheet, p. 3](https://homecomfort.resideo.com/resources/Content_Images/MOST%20Europe/Solutions/Thera-6/t3019-pd-en0h2115ge23r0520.pdf) |
| `resideo_thera6_remote` | **Thera-6 T3019** | Remote sensor | **8 min** | [Resideo T3019 datasheet, p. 3](https://homecomfort.resideo.com/resources/Content_Images/MOST%20Europe/Solutions/Thera-6/t3019-pd-en0h2115ge23r0520.pdf) |

### 4.3 IMI Heimeier

| `sensor` selection | TRV model | Sensor configuration | Published closing time | Online source |
| --- | --- | --- | ---: | --- |
| `imi_heimeier_k` | **Thermostatic Head K** | Integral/built-in sensor | **19 min** | [IMI Heimeier K datasheet, p. 2](https://cdn.tessa.imihy.eimed-project.de/555542/Thermostatic_head_K_EN_lq.pdf) |
| `imi_heimeier_dx` | **Thermostatic Head DX** | Built-in sensor | **24 min** | [IMI Heimeier DX datasheet, p. 2](https://cdn.tessa.imihy.eimed-project.de/557131/Thermostatic-head-DX_EN_lq.pdf) |

### 4.4 Generic technology reference (not a manufacturer product)

| `sensor` selection | Reference class | Indicative response time | Online source |
| --- | --- | ---: | --- |
| `wax_reference` | Wax-filled mechanical thermostat; **not offered by Danfoss** | **40 min** | [Danfoss technology comparison](https://www.danfoss.com/en-gb/products/dhs/radiator-and-room-thermostats/radiator-thermostats/radiator-thermostats-overview/) |

These profiles are **user-selectable reference scenarios**. Actual response depends on the specific product and test conditions. If a manufacturer revises its specifications or you have laboratory measurements, use `tau_sensor_s` or `response_time_min` to override the defaults. Source provenance is also documented in [REFERENCES.md](REFERENCES.md).

## 5. Inputs, outputs and Python integration

### 5.1 Main function

The single function `trv()` carries out the complete standalone calculation:

~~~python
trv(
    room_temperature_C,
    setpoint_C=20.0,
    dt_s=60.0,
    sensor="danfoss_redia",
    initial_sensor_C=None,
    tau_sensor_s=None,
    response_time_min=None,
    assumed_response_fraction=0.6321205588,
    mass_flow_max_kg_s=0.03,
    mass_flow_min_kg_s=0.0001,
)
~~~

The displayed default response fraction is rounded; the implementation uses `1.0 - math.exp(-1.0)`. Import the function with `from trv import trv`.

| Input | Meaning | Unit / format |
| --- | --- | --- |
| `room_temperature_C` | Prescribed room temperature at each sample | Sequence, °C |
| `setpoint_C` | Temperature setting | Scalar or matching sequence, °C |
| `dt_s` | Constant calculation time step | s |
| `sensor` | Catalogue selection key or `custom` | String |
| `initial_sensor_C` | Initial sensor temperature | °C; defaults to first room temperature |
| `tau_sensor_s` | Calibrated first-order time constant, takes precedence | s |
| `response_time_min` | Override catalogue response-time reference | min |
| `assumed_response_fraction` | Assumed response fraction used only for proxy conversion | Dimensionless, between 0 and 1 |
| `mass_flow_max_kg_s`, `mass_flow_min_kg_s` | Flow bounds used in simplified characteristic | kg/s |

### 5.2 Returned outputs

The result is a Python dictionary:

| Output key | Meaning |
| --- | --- |
| `time_s` | Time array [s] |
| `room_temperature_C` | Supplied room-temperature trajectory [°C] |
| `setpoint_C` | Setpoint trajectory [°C] |
| `sensor_temperature_C` | Modelled TRV sensor-temperature trajectory [°C] |
| `temperature_error_K` | Setpoint minus sensor temperature [K] |
| `mass_flow_kg_s` | Computed radiator water mass-flow characteristic [kg/s] |
| `sensor` | Selected sensor description |
| `reference_response_time_min` | Catalogue or user-specified response time [min], if available |
| `tau_sensor_s` | Time constant actually used [s] |
| `response_time_source` | Product-information URL or user input |

The function accepts room-temperature and setpoint sequences of equal length (or a scalar setpoint), and assumes a **constant time step**. It does not update room temperature or solve an external heat balance.

## 6. Experimental pre-validation: Amato et al. (2022)

**Open-access reference:** Amato, V., Hauge Broholt, T., Rævdal Lund Christensen, L., Elbæk Hedegaard, R., Dahl Knudsen, M. and Petersen, S. (2022). *Laboratory test of commercial smart radiator thermostats when used for load shifting*. CLIMA 2022. [doi:10.34641/clima.2022.163](https://doi.org/10.34641/clima.2022.163).

The authors experimentally investigated **Danfoss Eco 2**, **Eurotronic Spirit Z-Wave Plus**, and **MClimate Vicki**. Their Experiment 1 includes an increase in temperature setpoint to **28 °C for five hours**, followed by restoration of the initial setpoint. For the Danfoss Eco 2, the paper reports **maximum radiator water flow during the high-setpoint period**.

### 6.1 What our script actually checks

Run:

~~~bash
python prevalidation_amato_2022.py
~~~

The script reproduces the **qualitative high-setpoint control protocol** using explicitly **assumed**, not experimentally obtained, conditions:

- Initial setpoint 18 °C, raised to 28 °C for five hours, then restored to 18 °C.
- Assumed constant indoor temperature: 21 °C.
- Illustrative sensor time constant: 600 s; **not** a calibrated Danfoss Eco 2 value.
- Illustrative maximum water mass flow: 0.03 kg/s; **not** taken from the Amato measurements.
- Additional baseline and recovery periods chosen solely to display the response.

![Qualitative pre-validation protocol based on Amato et al. (2022)](figures/amato_2022_qualitative.png)

*Illustrative model output based on the literature's setpoint sequence; the room-temperature profile and simulated flow are not experimental data.*

The model exhibits high-demand flow saturation, which is **qualitatively consistent** with the reported Danfoss Eco 2 behaviour. This is **pre-validation / literature-informed benchmarking**, **not experimental parameter identification or quantitative validation**. No measured time-series data were used, and no experimental MAE or RMSE is claimed.

### 6.2 Transparent next steps

The paper indicates that its measurements can be requested from the corresponding author. Once available:

1. Obtain the time-aligned **setpoint**, **room temperature** and **measured radiator flow**, with sensor-temperature recordings where possible.
2. Record sensor type, time resolution, unit conversions, test conditions and any digitization or interpolation.
3. Identify parameters using one experimental period and test prediction against an **independent** period.
4. Compare measured and modelled flow using transient plots and reproducible **MAE/RMSE**, documenting discrepancies.
5. Where discrepancies are systematic, examine the need for pressure-dependent hydraulics, sensor positioning, hysteresis, actuator delay or electronic-controller dynamics.

The existing script accepts appropriately formatted measured data using:

~~~bash
python prevalidation_amato_2022.py --measured-csv path/to/measurements.csv
~~~

See [data/README.md](data/README.md) for the required CSV format. No data from Amato et al. are redistributed in this repository.

## 7. Verification, assumptions and limitations

### Numerical verification

Run the automated unit tests with no third-party dependencies:

~~~bash
python -m unittest discover -s tests -v
~~~

The tests check the implementation's mathematical behaviour and basic input handling. **Passing numerical tests is not equivalent to agreement with physical TRV experiments.**

### Model assumptions

- First-order, lumped sensor response.
- Zero-order-hold room temperature between samples.
- Simplified quadratic relation between setpoint error and water mass flow.
- User-specified minimum and maximum flow bounds; pressure-drop/valve-$K_v$ relationships not included.
- Hysteresis, actuator dead band, valve-stem travel dynamics and electronic PI/PID control are neglected.
- The manufacturer catalogue supplies **provisional response-time references**, not independently fitted model coefficients.
- Sensor temperature is assumed representative of the room-air input; local thermal effects from the radiator or sensor mounting are not simulated.

**Applicability:** suitable as an educational, research and sensitivity-analysis component for simplified hydronic radiator and district-heating simulations. It must not be used as a certified product-performance model without case-specific calibration and validation.

## 8. Repository layout and reproducibility

~~~text
dh-trv-model/
├── trv.py                         # Standalone TRV calculation function
├── example_trv.py                 # General example and illustrative plots
├── prevalidation_amato_2022.py    # Literature-informed qualitative benchmark
├── tests/test_trv.py              # Numerical tests
├── data/README.md                 # Measured data CSV requirements
├── figures/                       # Clearly labelled illustrative plots
├── REFERENCES.md                  # Technical references and provenance
├── CITATION.cff                   # Citation metadata
├── requirements.txt               # Optional visualization dependency
├── LICENSE                        # MIT licence
└── .github/workflows/tests.yml    # Automated tests via GitHub Actions
~~~

To reproduce the examples, run the two scripts from the repository root. Plots are optional. Computed CSV files are written to `output/`; the `figures/` files are illustrative examples already supplied in the repository.

## 9. Related transient radiator model

This repository intentionally remains a **standalone TRV model**. It is complementary to the author's separately released:

**[Transient Hydronic Radiator Thermal Model (Python)](https://github.com/DrTol/dh-transient-radiator-model)**.

In a future coupled application, the TRV model could supply the time-dependent radiator flow characteristic while the radiator model evaluates water temperatures and heat emission, and a building model determines room temperature. Consistent time integration and hydraulically feasible flows would be required.

**No coupled TRV–radiator–building simulation is supplied in this release.**

## 10. Scientific references and citation

### Cite the software release

**Tol, H. İ. (2026).** *Transient Thermostatic Radiator Valve (TRV) Model in Python* (Version v1.0.0) [Computer software]. Zenodo. **https://doi.org/10.5281/zenodo.25229545**

The DOI above identifies the published **v1.0.0** software release. For analyses that use the software, cite the particular version employed and acknowledge the underlying scientific references below. This Zenodo DOI is distinct from the DOI of the 2023 journal article.

**[GitHub v1.0.0 release](https://github.com/DrTol/dh-trv-model/releases/tag/v1.0.0)** · **[Zenodo v1.0.0 record](https://doi.org/10.5281/zenodo.25229545)** · **[Citation metadata](CITATION.cff)**


**[1] Original TRV modelling foundation**

Xu, B., Fu, L. and Di, H. (2008). *Dynamic simulation of space heating systems with radiators controlled by TRVs in buildings*. **Energy and Buildings**, **40**, 1755–1764. https://doi.org/10.1016/j.enbuild.2008.03.004.

**[2] Mathematical formulation adopted in this code**

Tol, H. İ. and Madessa, H. B. (2023). *Development of a white-box dynamic building thermal model integrated with a heating system*. **Journal of Building Engineering**, **68**, 106038. Section 2.1.3, Equations (10)–(12). https://doi.org/10.1016/j.jobe.2023.106038.

**[3] Experimental pre-validation reference**

Amato, V., Hauge Broholt, T., Rævdal Lund Christensen, L. R., Elbæk Hedegaard, R., Dahl Knudsen, M. and Petersen, S. (2022). *Laboratory test of commercial smart radiator thermostats when used for load shifting*. **CLIMA 2022 Conference**. https://doi.org/10.34641/clima.2022.163.

**Please cite the software DOI above when using this GitHub release.** Cite Xu et al. (2008) for the original TRV modelling concept, Tol and Madessa (2023) for the particular mathematical formulation, and Amato et al. (2022) when discussing the qualitative experimental benchmark. Software metadata are provided in [CITATION.cff](CITATION.cff). Manufacturer product references appear in [Section 4](#4-manufacturer-trv-response-time-catalogue) and [REFERENCES.md](REFERENCES.md).

## 11. Acknowledgements and dedication

Above all, I express my gratitude to **Allah (C.C.), the Creator of all**, and reflect with humility on His beautiful name **Al-‘Alīm (The All-Knowing)**. This name is a reminder that all knowledge ultimately belongs to Him, and that the pursuit and sharing of knowledge should be undertaken with gratitude, responsibility and humility.

**This work is dedicated to the loving memory of my parents, Esma Tol and Bekir Tol.** Their memory remains a lasting source of motivation and meaning in my life and work.

I also express my sincere thanks to the **open-source community**. Its commitment to sharing knowledge, methods and source code has encouraged me to publish my own research tools and make them accessible to other researchers, engineers and interested users.

## 12. Licence

The source code is distributed under the **MIT Licence**, as stated in [LICENSE](LICENSE). Cited journal articles, manufacturer documents and experimental datasets remain subject to their own respective rights and conditions.

---

**Keywords:** thermostatic radiator valve, TRV, thermostat response time, radiator water flow, dynamic simulation, hydronic heating, district heating, building energy modelling, thermal dynamics, temperature control, low-temperature heating, Python, open-source energy modelling.
