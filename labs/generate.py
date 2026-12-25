#!/usr/bin/env python3
"""Sinh dữ liệu giả lập có seed, kèm đáp án độc lập trong expected.json.

Đáp án tính từ sự kiện gốc trước khi cài lỗi, không tính ngược từ file raw.
Chỉ dùng Python standard library.
"""
import argparse
from collections import Counter, defaultdict
import csv
from datetime import datetime, timedelta, timezone
import json
from pathlib import Path
import random
import shutil

START = datetime(2026, 11, 1, tzinfo=timezone.utc)
MOVE_AT = START + timedelta(days=3, hours=10)  # thời điểm một số xe đổi dealer
BUSINESS_TZ = timezone(timedelta(hours=7))  # business date của dealer
FOREVER = '9999-12-31T00:00:00Z'
CODES = ['P0A80', 'P0AA6', 'U0100', 'B1000', 'C1201']


def iso(moment):
    return moment.strftime('%Y-%m-%dT%H:%M:%SZ')


class RawWriter:
    """Ghi vào raw/<dataset>/ingest_date=YYYY-MM-DD/<file>, đếm số dòng."""

    def __init__(self, root):
        self.root, self.files, self.lines = root, {}, Counter()

    def write(self, dataset, filename, ingested, line):
        key = (dataset, f'ingest_date={ingested:%Y-%m-%d}')
        if key not in self.files:
            folder = self.root / dataset / key[1]
            folder.mkdir(parents=True, exist_ok=True)
            self.files[key] = (folder / filename).open('w', encoding='utf-8')
        self.files[key].write(line + '\n')
        self.lines[dataset] += 1

    def close(self):
        for file in self.files.values():
            file.close()


def dealer_history(vehicles):
    rows = []
    for i in range(vehicles):
        vehicle = f'V{i:03}'
        dealer = 'D01' if i % 10 < 6 else f'D{2 + i % 4:02}'  # D01 cố ý bị skew
        if i % 5 == 0:
            rows += [(vehicle, dealer, '2026-01-01T00:00:00Z', iso(MOVE_AT)), (vehicle, 'D06', iso(MOVE_AT), FOREVER)]
        else:
            rows.append((vehicle, dealer, '2026-01-01T00:00:00Z', FOREVER))
    return rows


def dealer_at(history, vehicle, moment):
    return next(d for v, d, start, end in history[vehicle] if start <= iso(moment) < end)


def telemetry(rng, out, history, events, days):
    vehicles = sorted(history)
    moved = [v for v in vehicles if len(history[v]) == 2]
    daily, by_dealer = Counter(), Counter()  # đơn vị 0,1 km để cộng chính xác
    for n in range(events):
        if n < len(moved):
            vehicle, at = moved[n], MOVE_AT  # sự kiện đúng biên hiệu lực
        else:
            vehicle, at = rng.choice(vehicles), START + timedelta(seconds=rng.randrange(days * 86400))
        km = rng.randint(1, 400)
        ingested = at + timedelta(seconds=rng.randint(1, 300))
        if rng.random() < 0.03:
            ingested += timedelta(hours=rng.randint(3, 48))  # đến muộn
        rows, draw = [(1, km, ingested)], rng.random()
        if draw < 0.04:
            corrected = ingested + timedelta(hours=rng.randint(1, 24))
            km = rng.randint(1, 400)
            rows.append((2, km, corrected))
            if draw < 0.01:  # bản cũ được gửi lại SAU bản sửa
                rows.append((1, rows[0][1], corrected + timedelta(hours=1)))
        elif draw < 0.09:
            rows.append((1, km, ingested + timedelta(minutes=10)))
        for version, tenth_km, arrival in rows:
            out.write('telemetry', 'part-000.jsonl', arrival, json.dumps({
                'event_id': f'e{n:08}', 'vehicle_id': vehicle, 'event_time': iso(at), 'ingested_at': iso(arrival),
                'version': version, 'distance_delta_km': tenth_km / 10}))
        daily[f'{vehicle}|{at:%Y-%m-%d}'] += km
        by_dealer[f'{dealer_at(history, vehicle, at)}|{at:%Y-%m-%d}'] += km

    bad = max(4, events // 200)
    for n in range(bad):
        at = START + timedelta(seconds=rng.randrange(days * 86400))
        record = {'event_id': f'bad{n:06}', 'vehicle_id': 'V000', 'event_time': iso(at), 'ingested_at': iso(at),
                  'version': 1, 'distance_delta_km': 1.0}
        if n % 4 == 1:
            del record['vehicle_id']
        elif n % 4 == 2:
            record['distance_delta_km'] = -5.0
        elif n % 4 == 3:
            record['event_time'] = record['event_time'].rstrip('Z')  # thiếu timezone
        line = json.dumps(record)
        out.write('telemetry', 'part-000.jsonl', at, line[:-9] if n % 4 == 0 else line)
    return {
        'telemetry': {'raw_lines': out.lines['telemetry'], 'quarantined': bad, 'logical_events': events,
                      'total_km': sum(daily.values()) / 10},
        'vehicle_daily_km': {k: v / 10 for k, v in sorted(daily.items())},
        'dealer_daily_km': {k: v / 10 for k, v in sorted(by_dealer.items())},
    }


def service_orders(rng, out, history, orders, days):
    vehicles, status, opened_by, closed_hours = sorted(history), Counter(), Counter(), 0
    for n in range(orders):
        vehicle, customer = rng.choice(vehicles), rng.randrange(200)
        opened = START + timedelta(seconds=rng.randrange(days * 86400))
        dealer = dealer_at(history, vehicle, opened)
        hours, draw = rng.randint(1, 72), rng.random()
        closed = opened + timedelta(hours=hours)
        states = [('open', None, opened)]
        if draw < 0.7:
            states.append(('closed', closed, closed))
            if draw < 0.07:
                states.append(('open', None, closed + timedelta(hours=2)))  # mở lại
        elif draw < 0.8:
            states.append(('cancelled', None, closed))
        for version, (state, closed_at, arrival) in enumerate(states, 1):
            line = json.dumps({
                'order_id': f'o{n:07}', 'vehicle_id': vehicle, 'dealer_id': dealer, 'status': state,
                'opened_at': iso(opened), 'closed_at': iso(closed_at) if closed_at else None, 'version': version,
                'ingested_at': iso(arrival), 'customer_id': f'C{customer:04}',
                'customer_phone': f'0000-000-{customer:03}'})  # số giả, không gọi được
            for _ in range(2 if rng.random() < 0.05 else 1):
                out.write('service_orders', 'part-000.jsonl', arrival, line)
        status[states[-1][0]] += 1
        opened_by[f'{dealer}|{opened.astimezone(BUSINESS_TZ):%Y-%m-%d}'] += 1
        if states[-1][0] == 'closed':
            closed_hours += hours
    return {
        'orders_status': dict(sorted(status.items())),
        'orders_closed': {'count': status['closed'], 'sum_hours': closed_hours},
        'dealer_opened_orders': dict(sorted(opened_by.items())),
    }


def logs(rng, out, vehicles, lines, days):
    codes, malformed = Counter(), 0
    for n in range(lines):
        at = START + timedelta(seconds=n * days * 86400 // lines)
        if n % 100 == 99:
            out.write('logs', 'vehicle.log', at, f'<<corrupt {rng.getrandbits(64):016x}')
            malformed += 1
            continue
        code = CODES[min(rng.randrange(8), 4)]
        line = (f'{iso(at)} {rng.choice(("INFO", "WARN", "ERROR"))} vehicle={rng.choice(vehicles)} code={code} '
                f'seq={n} msg="trace {rng.getrandbits(512):0128x}"')
        for _ in range(2 if n % 50 == 0 else 1):  # dòng lặp giống hệt
            out.write('logs', 'vehicle.log', at, line)
        codes[code] += 1
    return {'logs': {'raw_lines': out.lines['logs'], 'malformed': malformed}, 'logs_by_code': dict(sorted(codes.items()))}


def generate(root, seed=7, events=10_000, vehicles=50, days=7, log_lines=None):
    raw, answers = root / 'raw', root / 'expected.json'
    if raw.exists():
        if not answers.exists():
            raise SystemExit(f'{raw} đã tồn tại nhưng không do script này tạo; chọn --out khác.')
        shutil.rmtree(raw)
    raw.mkdir(parents=True)
    history = defaultdict(list)
    with (raw / 'dealer_history.csv').open('w', newline='', encoding='utf-8') as file:
        writer = csv.writer(file, lineterminator='\n')
        writer.writerow(['vehicle_id', 'dealer_id', 'valid_from', 'valid_to'])
        for row in dealer_history(vehicles):
            history[row[0]].append(row)
            writer.writerow(row)
    out = RawWriter(raw)
    try:
        # Mỗi dataset có generator riêng: đổi số dòng log không làm đổi telemetry.
        expected = telemetry(random.Random(f'{seed}-telemetry'), out, history, events, days)
        expected |= service_orders(random.Random(f'{seed}-orders'), out, history, max(50, events // 20), days)
        expected |= logs(random.Random(f'{seed}-logs'), out, sorted(history), log_lines or events, days)
    finally:
        out.close()
    answers.write_text(json.dumps(expected, indent=1) + '\n', encoding='utf-8')
    return expected


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--out', type=Path, default=Path(__file__).resolve().parent / 'data')
    parser.add_argument('--seed', type=int, default=7)
    parser.add_argument('--events', type=int, default=10_000)
    parser.add_argument('--log-lines', type=int, help='mặc định bằng --events; khoảng 240 byte mỗi dòng')
    args = parser.parse_args()
    summary = generate(args.out, args.seed, args.events, log_lines=args.log_lines)
    print(json.dumps({k: summary[k] for k in ('telemetry', 'orders_status', 'logs')}, indent=1))
    print(f'Dữ liệu: {args.out / "raw"}\nĐáp án: {args.out / "expected.json"} (tự làm xong mới mở)')
