#!/usr/bin/env python3

import re
import json
import argparse
import statistics
from collections import Counter, defaultdict


_TS_PATS = [
    re.compile(r'^\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}(?:Z|[+-]\d{2}:?\d{2})?\s'),
    re.compile(r'^\d{4}/\d{2}/\d{2} \d{2}:\d{2}:\d{2}\s'),
    re.compile(r'^\d{2}-[A-Za-z]{3}-\d{4} \d{2}:\d{2}:\d{2}\s'),
    re.compile(r'^\d{10}\s'),
]

_CORE = re.compile(
    r'(\d{1,3}(?:\.\d{1,3}){3})\s+'
    r'([A-Z]+)\s+'
    r'(\S+)\s+'
    r'(\d{3}|-)\s*'
    r'(\d+(?:\.\d+)?(?:ms|s)?)?'
)


def strip_timestamp(line):
    for pat in _TS_PATS:
        match = pat.match(line)

        if match:
            return line[match.end():]

    return line


def get_first(data, keys):
    for key in keys:
        if key in data:
            return data[key]

    return None


def parse_rt(raw):
    if not raw:
        return None

    raw = str(raw).strip()

    try:
        if raw.endswith('ms'):
            return float(raw[:-2])

        if raw.endswith('s'):
            return float(raw[:-1]) * 1000

        return float(raw)

    except ValueError:
        return None

def looks_like_ip(ip):
    parts = ip.split('.')

    if len(parts) != 4:
        return False

    try:
        return all(0 <= int(p) <= 255 for p in parts)

    except ValueError:
        return False

def parse_json_line(data):
    ip = get_first(
        data,
        ('ip', 'remote_addr', 'client_ip')
    )

    method = get_first(
        data,
        ('method', 'http_method', 'verb')
    )

    path = get_first(
        data,
        ('path', 'url', 'endpoint', 'uri')
    )

    raw_status = get_first(
        data,
        ('status', 'status_code', 'response_code')
    )

    status = None

    if raw_status is not None:
        try:
            status = int(raw_status)

        except (ValueError, TypeError):
            pass

    raw_rt = get_first(
        data,
        ('response_time', 'duration', 'elapsed')
    )

    rt = parse_rt(raw_rt)

    return {
        'json': True,
        'ip': ip,
        'method': method,
        'path': path,
        'status': status,
        'rt_ms': rt,
    }


def parse_line(line):
    line = line.strip()

    if line.startswith('{'):
        try:
            data = json.loads(line)
            return parse_json_line(data)

        except json.JSONDecodeError:
            return {'malformed': True}

    if not line:
        return None

    line = strip_timestamp(line)

    match = _CORE.match(line)

    if not match:
        return {'malformed': True}

    ip, method, path, status_raw, rt_raw = match.groups()
    if not looks_like_ip(ip):
        return {'malformed': True}

    status = None

    if status_raw != '-':
        try:
            status = int(status_raw)

        except ValueError:
            pass

    return {
        'ip': ip,
        'method': method,
        'path': path,
        'status': status,
        'rt_ms': parse_rt(rt_raw),
    }


def analyze(filepath):
    total = 0
    blank = 0
    malformed = 0
    json_lines = 0
    missing_status = 0

    status_dist = Counter()

    endpoint_times = defaultdict(list)

    ip_total = Counter()
    ip_errors = Counter()

    with open(filepath, encoding='utf-8', errors='replace') as f:
        for raw in f:
            total += 1

            entry = parse_line(raw)

            if entry is None:
                blank += 1
                continue

            if entry.get('malformed'):
                malformed += 1
                continue

            if entry.get('json'):
                json_lines += 1

            ip = entry.get('ip')
            status = entry.get('status')

            if ip:
                ip_total[ip] += 1

                if status and status >= 400:
                    ip_errors[ip] += 1

            if status is None:
                missing_status += 1
            else:
                status_dist[status] += 1

            path = entry.get('path')
            rt = entry.get('rt_ms')

            if path and rt is not None:
                endpoint_times[path].append(rt)

    parsed_ok = total - blank - malformed

    print(f'\n=== log analysis: {filepath} ===\n')

    print(f'total lines     : {total:,}')
    print(f'parsed ok       : {parsed_ok:,}')
    print(f'blank lines     : {blank:,}')
    print(f'malformed lines : {malformed:,}')

    if total:
        print(f'malformed pct   : {(malformed / total) * 100:.1f}%')

    print(f'json log lines  : {json_lines:,}')
    print(f'missing status  : {missing_status:,}')

    print('\nstatus distribution:')

    if status_dist:
        max_count = max(status_dist.values())

        for code, count in sorted(status_dist.items()):
            bar = '#' * (count * 30 // max_count)
            print(f'  {code}: {count:,} {bar}')

    else:
        print('  no status codes found')

    print('\nslowest endpoints by average response time:')

    if endpoint_times:
        averages = []

        for path, times in endpoint_times.items():
            avg = statistics.mean(times)
            averages.append((avg, path, len(times)))

        averages.sort(reverse=True)

        for avg, path, n in averages[:10]:
            print(f'  {avg:.1f}ms  {path}  ({n} reqs)')

    else:
        print('  no response time data')

    all_times = []

    for times in endpoint_times.values():
        all_times.extend(times)

    if all_times:
        all_times.sort()

        print('\nresponse times:')

        print(f'  mean   : {statistics.mean(all_times):.1f}ms')
        print(f'  median : {statistics.median(all_times):.1f}ms')

        n = len(all_times)

        # good enough percentile calc for this project
        print(f'  p95    : {all_times[int(n * 0.95)]:.1f}ms')
        print(f'  p99    : {all_times[int(n * 0.99)]:.1f}ms')

        print(f'  max    : {max(all_times):.1f}ms')

    print('\nsuspicious ips:')

    flagged = []

    for ip, total_req in ip_total.items():
        errs = ip_errors[ip]

        err_rate = errs / total_req if total_req else 0

        if total_req > 100 or err_rate > 0.3:
            flagged.append((err_rate, ip, total_req, errs))

    flagged.sort(reverse=True)

    if flagged:
        for err_rate, ip, total_req, errs in flagged[:10]:
            print(
                f'  {ip:<18} '
                f'{total_req:>5} reqs  '
                f'{errs:>4} errors  '
                f'{err_rate * 100:.0f}% error'
            )

    else:
        print('  none flagged')

    print('\nanomalies:')

    print(f'  malformed lines     : {malformed:,}')
    print(f'  json format lines   : {json_lines:,}')
    print(f'  missing status code : {missing_status:,}')


def main():
    parser = argparse.ArgumentParser(
        description='simple log analyzer'
    )

    parser.add_argument(
        'logfile',
        help='path to log file'
    )

    args = parser.parse_args()

    analyze(args.logfile)


if __name__ == '__main__':
    main()