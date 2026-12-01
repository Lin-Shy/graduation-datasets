"""Regression checks on real published-figure extractions, not synthetic data."""
from pathlib import Path
import csv
import hashlib
import json
import math
import unittest

BENCH=Path(__file__).resolve().parents[1]
ASSETS=BENCH/'references/experiments/round3-digitization'

def readjson(p):return json.loads(p.read_text(encoding='utf-8'))
def rows(p):
    with p.open(encoding='utf-8',newline='') as f:return list(csv.DictReader(f))

class PublishedFigureAssets(unittest.TestCase):
    def test_real_sources_are_pdf_and_match_recorded_hash(self):
        for folder in ('gavart_IRSN027_figure16','gajewski_day1_B1_trial2'):
            m=readjson(ASSETS/folder/'source_metadata.json')
            p=BENCH/m['source_file']
            self.assertEqual(p.read_bytes()[:5],b'%PDF-')
            self.assertEqual(hashlib.sha256(p.read_bytes()).hexdigest(),m['source_sha256'])

    def test_log_calibration_independent_two_anchor_reconstruction(self):
        folder=ASSETS/'gavart_IRSN027_figure16'
        anchors=readjson(folder/'calibration.json')['axis_y']['anchors']
        # Independent log interpolation from .1 and 100 ticks. A linear map
        # gives the wrong values by orders of magnitude at the central points.
        (y0,v0),(y1,v1)=anchors[0],anchors[-1]
        for r in rows(folder/'digitized_scalars.csv'):
            y=float(r['pixel_y'])
            expected=10**(math.log10(v0)+(y-y0)/(y1-y0)*(math.log10(v1)-math.log10(v0)))
            self.assertLess(abs(expected/float(r['peak_overpressure_over_ambient'])-1),.002)
        self.assertLess(float(rows(folder/'digitized_scalars.csv')[2]['peak_overpressure_over_ambient']),10)

    def test_irSN_only_five_original_markers_no_isL_alias(self):
        f=ASSETS/'gavart_IRSN027_figure16'
        r=rows(f/'digitized_scalars.csv')
        self.assertEqual([int(x['angle_deg']) for x in r],[30,60,90,120,150])
        self.assertTrue(all(x['unit']=='1' for x in r))
        self.assertEqual(readjson(f/'source_metadata.json')['selected_series'],'IRSN 0.27m purple-blue crosses, NOT ISL cyan circles')
        self.assertEqual(len(readjson(f/'vector_markers.json')),5)

    def test_johansson_native_and_midpoint_peaks_cannot_be_confused(self):
        f=ASSETS/'johansson_location4_FF02'
        raw=rows(f/'native_path.csv'); display=rows(f/'pressure_history_si.csv')
        rp=max(float(x['pressure']) for x in raw)
        dp=max(float(x['overpressure_pa']) for x in display)
        self.assertGreater(rp-dp,5000)
        self.assertLess(abs(rp/1000-119),.2)
        q=readjson(f/'digitization_quality.json')
        self.assertAlmostEqual(rp,q['native_envelope_peak_Pa'])
        self.assertAlmostEqual(dp,q['centerline_peak_Pa'])
        self.assertFalse(q['formal_scoring_eligible'])
        self.assertGreater(q['uncertainty']['largest_same_x_pressure_range_Pa'],60000)

    def test_johansson_full_path_retains_repeated_time_quantization(self):
        r=rows(ASSETS/'johansson_location4_FF02/native_path.csv')
        self.assertLess(len(set(x['time'] for x in r)),len(r))
        self.assertTrue(all(x['sensor_id']=='FF02' for x in r))
        self.assertTrue(all(x['time_unit']=='s' and x['pressure_unit']=='Pa' for x in r))

    def test_partial_curve_never_claims_full_window_or_impulse(self):
        f=ASSETS/'gajewski_day1_B1_trial2';q=readjson(f/'digitization_quality.json')
        r=rows(f/'digitized_curve.csv')
        self.assertTrue(q['partial_curve'])
        self.assertLess(max(float(x['time']) for x in r),.005)
        self.assertEqual(q['quality_status'],'low_confidence')
        self.assertFalse(q['formal_scoring_eligible'])
        self.assertLess(abs(q['published_table_crosscheck']['difference_kPa']),.2)
        self.assertTrue(q['curve_confusion']['thin_impulse_same_color'])

    def test_all_extractions_keep_human_review_pending(self):
        paths=list(ASSETS.glob('*/digitization_quality.json'))
        self.assertEqual(len(paths),6)
        for p in paths:
            q=readjson(p)
            self.assertEqual(q['data_tier'],'R3')
            self.assertEqual(q['review']['status'],'pending')
            self.assertFalse(q['formal_scoring_eligible'])
            self.assertEqual(q['independent_human_repeat']['status'],'pending')

    def test_every_delivered_provenance_hash_resolves(self):
        for p in ASSETS.glob('*/extraction_provenance.json'):
            for name,expected in readjson(p)['hashes'].items():
                actual=p.parent/name
                self.assertTrue(actual.is_file(),str(actual))
                self.assertEqual(hashlib.sha256(actual.read_bytes()).hexdigest(),expected,str(actual))

    def test_source_misprint_is_preserved_not_silently_corrected(self):
        a=readjson(ASSETS/'source_physical_audit.json')['A04']
        self.assertTrue(a['original_units_preserved'])
        self.assertEqual(a['resolution_status'],'awaiting_human_review')
        self.assertAlmostEqual(a['required_density_kg_m3_for_200g'],1600000)

if __name__=='__main__':unittest.main()
