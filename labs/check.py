#!/usr/bin/env python3
"""So kết quả tự làm với đáp án của bộ dữ liệu đang dùng.

File kết quả là JSON cùng cấu trúc với expected.json, chỉ cần các mục đã làm,
ví dụ {"telemetry": {"logical_events": 10000}}. Số được phép lệch 0,001.
"""
import argparse
import json
from pathlib import Path


def differences(expected, actual, partial):
    """partial=True: chỉ chấm các trường đã nộp. False: mọi khóa phải khớp."""
    if not isinstance(actual, dict):
        return ['phải là một object JSON']
    problems = [f'thừa khóa {k!r}' for k in actual if k not in expected]
    if not partial:
        problems += [f'thiếu khóa {k!r}' for k in expected if k not in actual]
    for key in expected.keys() & actual.keys():
        value, answer = actual[key], expected[key]
        if isinstance(answer, (int, float)):
            ok = isinstance(value, (int, float)) and not isinstance(value, bool) and abs(value - answer) <= 0.001
        else:
            ok = value == answer
        if not ok:
            problems.append(f'{key!r}: giá trị {value!r} chưa đúng')
    return sorted(problems)


def check(expected, results):
    report = {}
    for section, actual in results.items():
        if section not in expected:
            report[section] = [f'mục không tồn tại; các mục hợp lệ: {", ".join(expected)}']
        else:
            # Bảng theo khóa ('a|b') phải đủ dòng; mục tổng hợp được nộp từng phần.
            keyed = section not in ('telemetry', 'logs')
            report[section] = differences(expected[section], actual, partial=not keyed)
    return report


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('results', type=Path)
    parser.add_argument('--expected', type=Path, default=Path(__file__).resolve().parent / 'data' / 'expected.json')
    args = parser.parse_args()
    report = check(json.loads(args.expected.read_text(encoding='utf-8')), json.loads(args.results.read_text(encoding='utf-8')))
    if not report:
        raise SystemExit('File kết quả chưa có mục nào để chấm.')
    for section, problems in report.items():
        print(f'{"ĐẠT " if not problems else "SAI "} {section}')
        for problem in problems[:5]:
            print(f'       - {problem}')
        if len(problems) > 5:
            print(f'       … và {len(problems) - 5} lỗi khác')
    raise SystemExit(any(report.values()))
