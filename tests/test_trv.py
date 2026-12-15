"""Tests of Eq. (10)-(12) implementation. Standard-library unittest."""
import math
import unittest
from trv import trv


class TestTRV(unittest.TestCase):
    def test_constant_room_sensor_equilibrium(self):
        r = trv([20.0] * 11, setpoint_C=20.0, sensor="custom", tau_sensor_s=600.0)
        self.assertTrue(all(v == 20.0 for v in r["sensor_temperature_C"]))
        self.assertTrue(all(v == 0.0001 for v in r["mass_flow_kg_s"]))

    def test_exact_step_response(self):
        r = trv([18.0] * 20, sensor="custom", tau_sensor_s=600.0,
                initial_sensor_C=16.0, dt_s=60)
        for j, v in enumerate(r["sensor_temperature_C"]):
            self.assertAlmostEqual(v, 18 - 2*math.exp(-j*60/600), places=11)

    def test_zoh_alignment(self):
        # Change at j=1; sensor should only respond to new input over [1,2).
        r = trv([18.0, 25.0, 25.0], sensor="custom", tau_sensor_s=60,
                initial_sensor_C=18.0, dt_s=60)
        self.assertAlmostEqual(r["sensor_temperature_C"][1], 18.0)
        self.assertGreater(r["sensor_temperature_C"][2], 18.0)

    def test_setpoint_schedule_changes_flow_without_actuator_lag(self):
        r = trv([21.0] * 4, setpoint_C=[18, 28, 28, 18], sensor="custom",
                tau_sensor_s=600)
        self.assertAlmostEqual(r["mass_flow_kg_s"][0], 0.0001)
        self.assertAlmostEqual(r["mass_flow_kg_s"][1], 0.03)
        self.assertAlmostEqual(r["mass_flow_kg_s"][3], 0.0001)

    def test_manufacturer_profile(self):
        r = trv([20.0], sensor="danfoss_redia")
        self.assertEqual(r["reference_response_time_min"], 18.0)
        self.assertAlmostEqual(r["tau_sensor_s"], 18*60)

    def test_calibrated_tau_overrides_manufacturer(self):
        r = trv([20], sensor="danfoss_redia", tau_sensor_s=250)
        self.assertEqual(r["tau_sensor_s"], 250)
        self.assertEqual(r["reference_response_time_min"], 18.0)

    def test_very_large_error_is_bounded_and_monotonic_at_high_end(self):
        outputs = []
        for setpoint in [21, 22, 24, 28, 200]:
            r = trv([20], sensor="custom", tau_sensor_s=1,
                    setpoint_C=setpoint)
            outputs.append(r["mass_flow_kg_s"][0])
        self.assertTrue(all(0 <= v <= .03 for v in outputs))
        self.assertTrue(all(x <= y for x, y in zip(outputs, outputs[1:])))

    def test_setpoint_array_length_validation(self):
        with self.assertRaises(ValueError):
            trv([19, 20], setpoint_C=[20])

    def test_parameters_validation(self):
        for kwargs in [{"dt_s": 0}, {"sensor": "nonexistent"},
                       {"sensor": "custom"}, {"tau_sensor_s": -2},
                       {"response_time_min": -3},
                       {"mass_flow_min_kg_s": .04}]:
            with self.subTest(kwargs=kwargs), self.assertRaises(ValueError):
                trv([20], **kwargs)

    def test_no_numpy_required(self):
        r = trv([18, 19, 20], setpoint_C=20, sensor="imi_heimeier_k")
        self.assertEqual(len(r["time_s"]), 3)


if __name__ == "__main__":
    unittest.main()
