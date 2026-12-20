import csv, json, tempfile, unittest
from pathlib import Path
import sys
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'src'))
import hawk_analyzer as h

def read_rows(path):
    with Path(path).open(newline='', encoding='utf-8') as f:
        return list(csv.DictReader(f))

class NormalizationTests(unittest.TestCase):
    def test_higher_better_monotonic(self):
        x=h.normalize([10,20,30],True); self.assertEqual(x,[0.0,50.0,100.0])
    def test_lower_better_monotonic(self):
        x=h.normalize([10,20,30],False); self.assertEqual(x,[100.0,50.0,0.0])
    def test_constant_values_neutral(self):
        self.assertEqual(h.normalize([5,5,5]),[50.0,50.0,50.0])
    def test_single_value(self): self.assertEqual(h.normalize([9]),[50.0])

class StatisticsTests(unittest.TestCase):
    def test_percentile_interpolation(self): self.assertAlmostEqual(h.percentile([0,10],25),2.5)
    def test_median_even_count(self): self.assertEqual(h.median([1,3,2,4]),2.5)

class InputTests(unittest.TestCase):
    def _temp_csv(self, path, headers, rows):
        with path.open('w',newline='',encoding='utf-8') as f:
            w=csv.DictWriter(f,fieldnames=headers,extrasaction='ignore'); w.writeheader(); w.writerows(rows)
    def test_empty_data_rejected(self):
        with tempfile.TemporaryDirectory() as td:
            p=Path(td)/'x.csv'; p.write_text('a,b\n')
            with self.assertRaises(h.HAWKError): h.read_csv(p,['a'],'test')
    def test_invalid_numeric_rejected(self):
        # A focused check of the numeric validation branch using supplied data copy.
        with tempfile.TemporaryDirectory() as td:
            rp=Path(td)/'runs.csv'; mp=Path(td)/'meta.csv'
            runs=read_rows(ROOT/'data/synthetic_hardware_runs.csv')
            meta=read_rows(ROOT/'data/synthetic_device_metadata.csv')
            runs[0]['cpu_score']='not-a-number'
            self._temp_csv(rp,h.RUN_REQUIRED,runs); self._temp_csv(mp,h.META_REQUIRED,meta)
            with self.assertRaises(h.HAWKError): h.load_inputs(rp,mp)
    def test_missing_metadata_rejected(self):
        with tempfile.TemporaryDirectory() as td:
            rp=Path(td)/'runs.csv'; mp=Path(td)/'meta.csv'
            runs=read_rows(ROOT/'data/synthetic_hardware_runs.csv')
            meta=read_rows(ROOT/'data/synthetic_device_metadata.csv')[:-1]
            self._temp_csv(rp,h.RUN_REQUIRED,runs); self._temp_csv(mp,h.META_REQUIRED,meta)
            with self.assertRaises(h.HAWKError): h.load_inputs(rp,mp)
    def test_device_class_mismatch_rejected(self):
        with tempfile.TemporaryDirectory() as td:
            rp=Path(td)/'runs.csv'; mp=Path(td)/'meta.csv'
            runs=read_rows(ROOT/'data/synthetic_hardware_runs.csv')
            meta=read_rows(ROOT/'data/synthetic_device_metadata.csv')
            runs[0]['device_class']='Laptop'
            self._temp_csv(rp,h.RUN_REQUIRED,runs); self._temp_csv(mp,h.META_REQUIRED,meta)
            with self.assertRaises(h.HAWKError): h.load_inputs(rp,mp)
    def test_minimum_repeat_count_enforced(self):
        grouped,meta=h.load_inputs(ROOT/'data/synthetic_hardware_runs.csv',ROOT/'data/synthetic_device_metadata.csv')
        grouped['PH-A']=grouped['PH-A'][:2]
        with self.assertRaises(h.HAWKError): h.aggregate(grouped,meta,3)

class ScoringTests(unittest.TestCase):
    def setUp(self):
        self.config=json.loads((ROOT/'config/scoring_profiles.json').read_text())
        grouped,meta=h.load_inputs(ROOT/'data/synthetic_hardware_runs.csv',ROOT/'data/synthetic_device_metadata.csv')
        self.devices=h.aggregate(grouped,meta,3)
    def test_12_devices_and_5_repeats(self):
        self.assertEqual(len(self.devices),12)
        self.assertTrue(all(d['runs']==5 for d in self.devices))
    def test_class_aware_scores_are_bounded(self):
        summary,ranks=h.score_devices(self.devices,self.config)
        for row in summary:
            for key in ['performance_index','energy_efficiency_index','reliability_index','reliability_risk_index','affordability_index']:
                self.assertGreaterEqual(row[key],0); self.assertLessEqual(row[key],100)
    def test_all_profiles_generated(self):
        summary,ranks=h.score_devices(self.devices,self.config)
        self.assertEqual(set(r['profile'] for r in ranks),set(self.config['profiles']))
        self.assertEqual(len(ranks),12*4)
    def test_rankings_separate_by_class(self):
        summary,ranks=h.score_devices(self.devices,self.config)
        for profile in self.config['profiles']:
            for cls in set(r['device_class'] for r in summary):
                rr=[r for r in ranks if r['profile']==profile and r['device_class']==cls]
                self.assertEqual(sorted(r['rank'] for r in rr),list(range(1,len(rr)+1)))
    def test_pareto_flag_exists(self):
        summary,ranks=h.score_devices(self.devices,self.config)
        self.assertTrue(all(isinstance(r['pareto_efficient'],bool) for r in summary))
    def test_other_device_class_does_not_change_phone_scores(self):
        summary1,_=h.score_devices(self.devices,self.config)
        extra=dict(self.devices[0]); extra.update({'device_id':'EXTREME-LAPTOP','device_class':'Laptop','median_cpu_score':10**9,'median_memory_bandwidth_gbps':10**9,'median_storage_read_mbps':10**9,'median_sustained_cpu_score':10**9,'energy_efficiency_score_per_w':10**9,'illustrative_price_inr':1,'median_peak_temp_c':-100,'median_throttle_events_per_30min':0,'median_stress_errors_per_100':0,'cpu_cv_pct':0})
        summary2,_=h.score_devices(self.devices+[extra],self.config)
        a={r['device_id']:r for r in summary1 if r['device_class']=='Smartphone'}
        b={r['device_id']:r for r in summary2 if r['device_class']=='Smartphone'}
        for did in a:
            self.assertAlmostEqual(a[did]['performance_index'],b[did]['performance_index'])
            self.assertAlmostEqual(a[did]['reliability_risk_index'],b[did]['reliability_risk_index'])

if __name__=='__main__': unittest.main(verbosity=2)
