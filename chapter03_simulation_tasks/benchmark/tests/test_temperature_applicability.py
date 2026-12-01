import math,unittest
from evaluator.temperature_applicability import temperature_diagnostic

class TemperatureApplicabilityTests(unittest.TestCase):
    def test_inactive_phase_temperature_is_not_a_physical_failure(self):
        r=temperature_diagnostic([0.,300.],[1.,1600.],[2.,3.],representation='phase_temperature',alpha=[0.,1.],residual_alpha=1e-10)
        self.assertTrue(r['sampled_state_constraint_passed']);self.assertEqual(r['inactive_cells'],1);self.assertEqual(r['active_mass_kg'],4800.)
    def test_shared_zero_is_not_exempted_by_air_volume_dominance(self):
        r=temperature_diagnostic([0.],[414.],[.000125],representation='shared_mixture')
        self.assertFalse(r['sampled_state_constraint_passed']);self.assertAlmostEqual(r['lower_bound_affected_mass_kg'],.05175)
        with self.assertRaisesRegex(ValueError,'cannot_be_phase_masked'):
            temperature_diagnostic([0.],[414.],[1.],representation='shared_mixture',alpha=[.258])
    def test_trace_phase_above_native_residual_is_still_checked(self):
        r=temperature_diagnostic([0.],[1600.],[1.],representation='phase_temperature',alpha=[2e-10],residual_alpha=1e-10)
        self.assertEqual(r['nonpositive_or_lower_bound_cells'],1)
    def test_negative_density_is_not_an_inactivity_escape(self):
        r=temperature_diagnostic([300.],[-1.],[1.],representation='shared_mixture')
        self.assertFalse(r['sampled_state_constraint_passed']);self.assertEqual(r['invalid_active_density_cells'],1)
    def test_unknown_eos_upper_range_remains_unestablished(self):
        r=temperature_diagnostic([100000.],[.001],[1.],representation='shared_mixture')
        self.assertFalse(r['upper_temperature_applicability_established'])
        self.assertEqual(r['meaningful_maximum_K'],100000.)
    def test_invalid_fraction_and_nonfinite_data_are_errors(self):
        for a in [-.01,1.01]:
            with self.assertRaises(ValueError):temperature_diagnostic([300.],[1.],[1.],representation='phase_temperature',alpha=[a],residual_alpha=0.)
        with self.assertRaises(ValueError):temperature_diagnostic([math.nan],[1.],[1.],representation='shared_mixture')
    def test_model_upper_bound_is_applied_when_explicit(self):
        r=temperature_diagnostic([300.,6000.],[1.,2.],[1.,3.],representation='shared_mixture',maximum=5000.)
        self.assertFalse(r['sampled_state_constraint_passed']);self.assertEqual(r['upper_bound_affected_mass_kg'],6.)
