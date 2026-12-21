import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import watch


class Recovery(unittest.TestCase):
    def setUp(self):
        self.states = {key: {'status': 'healthy'} for key in watch.SERVICES}

    def test_no_restart_on_feed_failure(self):
        self.assertIsNone(watch.plan(self.states, False, {}, 0))
        for code in (429, 500, 503):
            self.assertFalse(watch.denied({'worker': {'buses': {'error': f'TripShot HTTP {code}'}}}))

    def test_access_lock(self):
        for code in (401, 403):
            for feed in ('buses', 'arrivals'):
                self.assertTrue(watch.denied({'worker': {feed: {'error': f'TripShot HTTP {code}'}}}))
        self.assertEqual(watch.plan(self.states, True, {}, 0), ('worker', 'stop'))
        self.states['worker']['status'] = 'exited'
        self.assertIsNone(watch.plan(self.states, True, {}, 5000))

    def test_order_and_limits(self):
        for service in ('edge', 'api'):
            self.states[service]['status'] = 'exited'
        self.assertEqual(watch.plan(self.states, False, {}, 0), ('edge', 'start'))
        self.states['edge']['status'] = 'starting'
        self.assertIsNone(watch.plan(self.states, False, {}, 0))
        self.states['edge']['status'] = 'healthy'
        self.states['api']['status'] = 'unhealthy'
        attempts = {'api': [100, 200, 300]}
        for now in (301, 400):
            self.assertIsNone(watch.plan(self.states, False, attempts, now))
        self.assertEqual(watch.plan(self.states, False, attempts, 1001), ('api', 'restart'))
        self.assertIsNone(watch.plan(self.states, False, {'api': [10]}, 69))

    def test_gateway_replacement(self):
        ids = {k: str(i) * 64 for i, k in enumerate(watch.SERVICES)}
        rows = '\n'.join(f'{cid} running healthy 0' for cid in ids.values())
        replies = [rows, 'net:[2]', 'net:[1]', 'net:[2]', 'net:[2]', 'net:[2]']
        with patch.object(watch, 'docker', side_effect=replies):
            states = watch.inspect(ids)
        self.assertEqual(states['redis']['status'], 'disconnected')
        self.assertEqual(watch.plan(states, False, {}, 0), ('redis', 'restart'))

    def test_invalid_release(self):
        with self.assertRaises(ValueError):
            watch.inspect({k: 'a' * 64 for k in watch.SERVICES})

    def test_lock_survives_restart_and_no_payload_saved(self):
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            report = {'worker': {'arrivals': {'error': 'TripShot HTTP 403', 'rows': ['secret']}}}
            with patch.object(watch, 'ROOT', root), patch.object(watch, 'PUBLIC', root), \
                    patch.object(watch, 'inspect', return_value=self.states), patch.object(watch,'latency',return_value=3), \
                    patch.object(watch, 'diagnostics', side_effect=[report, {}]), \
                    patch.object(watch, 'docker', return_value='ok') as docker:
                ids = {s: s for s in self.states}
                watch.sample(ids, {}, None)
                self.assertTrue((root / 'denied').exists())
                docker.assert_any_call('stop', '-t', '6', 'worker', timeout=15)
                self.states['worker']['status'] = 'exited'
                watch.sample(ids, {}, None)
                self.assertFalse(any(c.args[0] == 'start' for c in docker.call_args_list))
                for path in root.glob('*.json'):
                    self.assertNotIn('secret', path.read_text())


if __name__ == '__main__':
    unittest.main()
