"""Unit tests of the simulation state model, without ROS middleware."""
import math
from pathlib import Path
import sys
from concurrent.futures import ThreadPoolExecutor
from threading import Barrier
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'src' / 'smartyard_transport'))
from smartyard_transport.core import YardState


class YardStateTests(unittest.TestCase):
    def setUp(self):
        self.yard = YardState()

    def test_initial_inventory(self):
        available, location, _ = self.yard.check('PLATE_001')
        self.assertTrue(available)
        self.assertEqual(location, 'STORAGE')
        self.assertEqual(len(self.yard.snapshot()), 2)

    def test_valid_trip_commits_location(self):
        self.assertTrue(self.yard.reserve('PLATE_001', 'CUTTING', 2.0)[0])
        self.yard.advance(0.5)
        self.assertEqual(self.yard.snapshot()[0][2:4], (0.5, True))
        self.yard.finish(True)
        self.assertEqual(self.yard.check('PLATE_001')[:2], (True, 'CUTTING'))

    def test_canceled_trip_keeps_source_and_releases_resource(self):
        self.yard.reserve('PLATE_001', 'CUTTING', 2.0)
        self.yard.advance(0.5)
        self.yard.finish(False)
        self.assertEqual(self.yard.check('PLATE_001')[:2], (True, 'STORAGE'))
        self.assertTrue(self.yard.reserve('PLATE_002', 'ASSEMBLY', 2.0)[0])

    def test_unknown_plate_and_zone_are_rejected(self):
        self.assertFalse(self.yard.reserve('UNKNOWN', 'CUTTING', 2.0)[0])
        self.assertFalse(self.yard.reserve('PLATE_001', 'UNKNOWN', 2.0)[0])
        self.assertEqual(self.yard.check('UNKNOWN')[:2], (False, 'UNKNOWN'))

    def test_same_location_is_rejected(self):
        self.assertFalse(self.yard.reserve('PLATE_001', 'STORAGE', 2.0)[0])

    def test_duration_validation(self):
        for duration in [0.0, -1.0, 0.9, 60.1, math.inf, -math.inf, math.nan]:
            with self.subTest(duration=duration):
                self.assertFalse(self.yard.reserve('PLATE_001', 'CUTTING', duration)[0])
        for duration in [1.0, 60.0]:
            self.assertTrue(self.yard.reserve('PLATE_001', 'CUTTING', duration)[0])
            self.yard.finish(False)

    def test_busy_resource_rejects_second_goal(self):
        self.yard.reserve('PLATE_001', 'CUTTING', 2.0)
        self.assertFalse(self.yard.reserve('PLATE_002', 'ASSEMBLY', 2.0)[0])
        self.assertFalse(self.yard.check('PLATE_002')[0])

    def test_emergency_blocks_new_goals(self):
        self.yard.set_emergency(True)
        self.assertFalse(self.yard.reserve('PLATE_001', 'CUTTING', 2.0)[0])
        self.assertFalse(self.yard.check('PLATE_001')[0])
        self.assertTrue(all(row[-1] for row in self.yard.snapshot()))
        self.yard.set_emergency(False)
        self.assertTrue(self.yard.check('PLATE_001')[0])

    def test_emergency_during_transport(self):
        self.yard.reserve('PLATE_001', 'CUTTING', 2.0)
        self.yard.set_emergency(True)
        with self.assertRaisesRegex(RuntimeError, 'Emergency'):
            self.yard.advance(0.5)
        self.yard.finish(False)
        self.yard.set_emergency(False)
        self.assertEqual(self.yard.check('PLATE_001')[:2], (True, 'STORAGE'))

    def test_only_one_concurrent_goal_can_reserve(self):
        barrier = Barrier(2)
        def reserve(plate):
            barrier.wait(timeout=3)
            return self.yard.reserve(plate, 'CUTTING', 2.0)[0]
        with ThreadPoolExecutor(max_workers=2) as executor:
            results = list(executor.map(reserve, ['PLATE_001', 'PLATE_002']))
        self.assertEqual(sum(results), 1)

    def test_progress_is_bounded_and_needs_active_goal(self):
        with self.assertRaises(RuntimeError):
            self.yard.advance(0.5)
        self.yard.reserve('PLATE_001', 'CUTTING', 2.0)
        self.yard.advance(-0.5)
        self.assertEqual(self.yard.snapshot()[0][2], 0.0)
        self.yard.advance(1.5)
        self.assertEqual(self.yard.snapshot()[0][2], 1.0)


if __name__ == '__main__':
    unittest.main()
