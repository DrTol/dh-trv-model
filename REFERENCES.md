# Sources and parameter provenance

## Primary modelling paper

Tol, H. İ., and Madessa, H. B. (2023). *Development of a white-box dynamic building thermal model integrated with a heating system.* Journal of Building Engineering 68, 106038. https://doi.org/10.1016/j.jobe.2023.106038

- Section 2.1.3, Equation (10): `tau_sensor * dT_sensor/dt = T_room - T_sensor`.
- Equation (11): exact discrete update under constant room temperature in the time step.
- Equation (12): prescribed piecewise quadratic temperature error to water mass-flow characteristic, with nominal cap 0.03 kg/s and minimum 0.0001 kg/s when error is non-positive.
- **Additional numerical safeguard:** For large positive errors, the raw quadratic eventually decreases and turns negative. This implementation caps its argument at the polynomial vertex and clamps to flow bounds. The safeguard is not part of the printed Equation (12). Users should not treat the polynomial as a universal manufacturer valve curve.

## Manufacturer reference data (nominal response / closing time)

These are manufacturer or category **response times**, not experimentally identified sensor time constants for Eq. (10). The selected catalogue time is converted to a first-order proxy only if the user does not specify `tau_sensor_s`.

| `sensor` key | Nominal time | Source | Context |
| --- | ---: | --- | --- |
| `danfoss_aero` | 10 min | https://designcenter.danfoss.com/products/p/015G4595 | Gas, built-in, product 015G4595 |
| `danfoss_redia` | 18 min | https://designcenter.danfoss.com/products/climate-solutions-for-heating/radiator-thermostats/radiator-sensors/room-sensor-mtrv/all-mtrv-room-sensors/danfoss-redia-sensors/p/015G3398?tab=attribute-details | Liquid, built-in, product 015G3398 |
| `danfoss_liquid_15`, `danfoss_liquid_22` | 15, 22 min | https://www.danfoss.com/en-gb/products/dhs/radiator-and-room-thermostats/radiator-thermostats/radiator-thermostats-overview/ | Broad class bounds, not specific product |
| `danfoss_electronic` | 1 min | Same Danfoss overview | Broad category, **not a Danfoss Eco 2 parameter** |
| `wax_reference` | 40 min | Same Danfoss overview | General wax-fill category, **not a Danfoss product** |
| `resideo_thera6` | 23 min | https://homecomfort.resideo.com/resources/Content_Images/MOST%20Europe/Solutions/Thera-6/t3019-pd-en0h2115ge23r0520.pdf | Thera-6 built-in sensor, EN 215 response time Z |
| `resideo_thera6_remote` | 8 min | Same Resideo datasheet | Thera-6 remote sensor |
| `imi_heimeier_k` | 19 min | https://assets.imi-hydronic.com/Documents/Catalogues/English_International/PDF_low/Thermostatic_head_K_EN_lq.pdf | Integral sensor, closing time |
| `imi_heimeier_dx` | 24 min | https://assets.imi-hydronic.com/Documents/Achive_www/Thermostatic_heads/old_Thermostatic-head-DX_EN_up_to_2019_Dec.pdf | Integral sensor, closing time; archived datasheet |

**EN 215:** manufacturer nominal response tests involve valve behaviour (often flow/stem movement), not direct observation of the internal physical sensor state. Therefore, mapping a quoted response time to the thermal time constant via a 63.2% criterion is an explicitly approximate **proxy**.

## Experimental qualitative pre-validation

Amato, V., Hauge Broholt, T., Christensen, L. R. L., Hedegaard, R. E., Knudsen, M. D., and Petersen, S. (2022). *Laboratory test of commercial smart radiator thermostats when used for load shifting.* CLIMA 2022. https://doi.org/10.34641/clima.2022.163

- Section 2.2, Experiment 1: setpoint increased to 28 °C for five hours, then returned to initial 18 °C or 22.5 °C.
- Figures 3 and 4 and Section 3: under the 28 °C step, **Danfoss Eco 2 increased flow to its maximum and stayed at that level until the setpoint was reduced**.
- Table 1: radiator water flow is measured once per minute; Danfoss Eco 2 sensor measurement is logged every 15 minutes.
- Section 6: experimental datasets are available on request, not deposited as open downloads.
- This project **does not** digitize, reproduce or redistribute their figures or imply numeric agreement.
- Their test devices are **electronic** and use internal control algorithms, while the present simplified model does not model PI control, motor travel time or radio connectivity.
