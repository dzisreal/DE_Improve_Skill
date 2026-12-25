"""Kiểm tra bộ sinh dữ liệu lab. Có lời giải mẫu: người học đọc sau khi tự làm."""
from collections import Counter
import csv
from datetime import datetime, timedelta
import json
from pathlib import Path
import sys
import tempfile
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'labs'))
from check import check
from generate import generate


def read_lines(root, dataset):
    return [line for f in sorted((root / 'raw' / dataset).rglob('part-*')) for line in f.read_text().splitlines()]


def latest(records, key):
    best = {}
    for r in records:
        if r[key] not in best or r['version'] > best[r[key]]['version']:
            best[r[key]] = r
    return list(best.values())


class LabDataTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        temp = tempfile.TemporaryDirectory()
        cls.addClassCleanup(temp.cleanup)
        cls.root = Path(temp.name)
        cls.expected = generate(cls.root, events=2000)

    def test_telemetry_answer_matches_independent_solution(self):
        good, bad = [], 0
        for line in read_lines(self.root, 'telemetry'):
            try:
                r = json.loads(line)
                if not r['vehicle_id'] or r['distance_delta_km'] < 0 or not r['event_time'].endswith('Z'):
                    raise ValueError
                good.append(r)
            except (ValueError, KeyError):
                bad += 1
        events = latest(good, 'event_id')
        with (self.root / 'raw' / 'dealer_history.csv').open() as file:
            history = list(csv.DictReader(file))
        daily, dealer = Counter(), Counter()
        for r in events:
            day = r['event_time'][:10]
            daily[f"{r['vehicle_id']}|{day}"] += r['distance_delta_km']
            match = [h['dealer_id'] for h in history
                     if h['vehicle_id'] == r['vehicle_id'] and h['valid_from'] <= r['event_time'] < h['valid_to']]
            self.assertEqual(len(match), 1)
            dealer[f'{match[0]}|{day}'] += r['distance_delta_km']
        report = check(self.expected, {
            'telemetry': {'raw_lines': len(good) + bad, 'quarantined': bad, 'logical_events': len(events),
                          'total_km': sum(daily.values())},
            'vehicle_daily_km': daily, 'dealer_daily_km': dealer})
        self.assertFalse(any(report.values()), report)

    def test_orders_answer_uses_business_date(self):
        orders = latest(map(json.loads, read_lines(self.root, 'service_orders')), 'order_id')
        opened = Counter()
        for o in orders:
            local = datetime.fromisoformat(o['opened_at'].replace('Z', '+00:00')) + timedelta(hours=7)
            opened[f"{o['dealer_id']}|{local:%Y-%m-%d}"] += 1
        report = check(self.expected, {'orders_status': Counter(o['status'] for o in orders), 'dealer_opened_orders': opened})
        self.assertFalse(any(report.values()), report)

    def test_planted_traps_catch_common_mistakes(self):
        rows = []
        for line in read_lines(self.root, 'telemetry'):
            try:
                rows.append(json.loads(line))
            except ValueError:
                pass
        rows = [r for r in rows if r['event_id'].startswith('e')]
        self.assertGreater(len(rows), len({r['event_id'] for r in rows}))
        by_arrival = {r['event_id']: r for r in sorted(rows, key=lambda r: r['ingested_at'])}
        wrong = sum(r['distance_delta_km'] for r in by_arrival.values())
        self.assertNotAlmostEqual(wrong, self.expected['telemetry']['total_km'], places=2)
        self.assertTrue(any(r['ingested_at'][:10] > r['event_time'][:10] for r in rows))

    def test_checker_reports_wrong_missing_and_unknown(self):
        report = check(self.expected, {'telemetry': {'logical_events': 1}, 'orders_status': {'open': None}, 'typo': {}})
        self.assertTrue(all(report.values()), report)

    def test_same_seed_is_reproducible_and_foreign_raw_is_kept(self):
        with tempfile.TemporaryDirectory() as temp:
            self.assertEqual(generate(Path(temp), events=2000), self.expected)
            (Path(temp) / 'expected.json').unlink()
            with self.assertRaises(SystemExit):
                generate(Path(temp), events=50)
            self.assertTrue((Path(temp) / 'raw' / 'telemetry').exists())


if __name__ == '__main__':
    unittest.main()
