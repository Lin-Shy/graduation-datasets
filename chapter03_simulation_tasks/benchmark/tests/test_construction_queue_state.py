import unittest
from evaluator.construction_queue_state import construction_queue_status
class QueueStateTests(unittest.TestCase):
    def test_budget_end_does_not_complete_pending_jobs(self):
        s=construction_queue_status(native_process_count=0,pending_jobs=23,active_jobs=0,stop_reason='queue_wall_budget_exhausted')
        self.assertFalse(s['whole_queue_completed']);self.assertTrue(s['collector_may_exit']);self.assertTrue(s['queue_budget_ended_with_pending_jobs'])
    def test_active_job_is_not_completed(self):
        s=construction_queue_status(native_process_count=1,pending_jobs=0,active_jobs=1,stop_reason=None)
        self.assertFalse(s['whole_queue_completed']);self.assertFalse(s['collector_may_exit'])
    def test_dispatch_queue_can_be_completed_without_scientific_approval(self):
        s=construction_queue_status(native_process_count=0,pending_jobs=0,active_jobs=0,stop_reason=None)
        self.assertTrue(s['whole_queue_completed']);self.assertNotIn('gold_generated',s)
