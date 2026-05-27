#!/usr/bin/env python3

import random
import json
import argparse
from datetime import datetime, timedelta


METHODS = ['GET', 'POST', 'PUT', 'DELETE', 'PATCH']

PATHS = [
    '/api/users',
    '/api/users/{id}',
    '/api/login',
    '/api/logout',
    '/api/products',
    '/api/products/{id}',
    '/api/orders',
    '/api/orders/{id}',
    '/api/orders/{id}/status',
    '/api/search',
    '/api/admin/users',
    '/api/reports',
    '/health',
    '/metrics',
    '/static/app.js',
    '/static/styles.css',
]

_STATUS_DIST = [
    (200, 55), (201, 8), (204, 4),
    (301, 2), (304, 4),
    (400, 4), (401, 5), (403, 2), (404, 6),
    (500, 4), (502, 2), (503, 1),
]

_STATUS_POOL = []

for code, weight in _STATUS_DIST:
    _STATUS_POOL.extend([code] * weight)

NORMAL_IPS = (
    [f'192.168.1.{i}' for i in range(1, 25)] +
    [f'10.0.0.{i}' for i in range(1, 8)]
)

BAD_IPS = [
    '45.33.32.156',
    '198.51.100.22',
    '203.0.113.7',
]

ALL_IPS = NORMAL_IPS + BAD_IPS

_BAD_LINES = [
    '',
    '   ',
    '---',
    'java.lang.NullPointerException: null',
    '\tat com.example.RequestHandler.handle(RequestHandler.java:58)',
    'WARN [2024-03-15 14:23] connection reset by peer',
    '[GC pause (G1 Evacuation Pause) 512ms]',
    'not a log line at all',
    '2024-03-15T14:23:01Z TRUNCATED',
    '{"broken": json}',
    '{"timestamp":"2024-03-15","ip":"192.168.1.1"',
    '192.168.1.1 GET /no-timestamp-or-status',
    '2024-03-15T14:23:01Z 192.168.1.1 GET',
    '2024-03-15T14:23:01Z 999.999.999.999 GET /api/test 200 20ms',
    '10.0.0.1 POST /api/login 500',
    '!@#$%^&*()',
]


def random_path():
    path = random.choice(PATHS)
    return path.replace('{id}', str(random.randint(1, 9999)))


def random_rt_ms():
    # mostly normal requests with occasionaly slow spikes
    if random.random() < 0.03:
        return random.uniform(800, 5000)

    return max(1.0, random.expovariate(1 / 120))


def fmt_iso(dt):
    return dt.strftime('%Y-%m-%dT%H:%M:%SZ')


def fmt_slash(dt):
    return dt.strftime('%Y/%m/%d %H:%M:%S')


def fmt_human(dt):
    return dt.strftime('%d-%b-%Y %H:%M:%S')


def fmt_epoch(dt):
    return str(int(dt.timestamp()))


_TS_FMTS = [
    fmt_iso,
    fmt_slash,
    fmt_human,
    fmt_epoch,
]

_TS_WEIGHTS = [70, 10, 10, 10]


def normal_line(dt, ip, method, path, status, rt_ms):
    ts = random.choices(
        _TS_FMTS,
        weights=_TS_WEIGHTS
    )[0](dt)

    rt_choice = random.choices(
        ['ms', 's', 'bare'],
        weights=[70, 15, 15]
    )[0]

    if rt_choice == 'ms':
        rt_str = f'{rt_ms:.0f}ms'

    elif rt_choice == 's':
        rt_str = f'{rt_ms / 1000:.3f}s'

    else:
        rt_str = f'{rt_ms:.0f}'

    if random.random() < 0.02:
        status_str = '-'
    else:
        status_str = str(status)

    line = f'{ts} {ip} {method} {path} {status_str} {rt_str}'

    # extra fields some loggers might append
    if random.random() < 0.08:
        agents = [
            '"Mozilla/5.0 (X11; Linux x86_64)"',
            '"curl/7.88"',
            '"python-requests/2.31"',
        ]

        line += f' {random.choice(agents)}'

    return line


def json_line(dt, ip, method, path, status, rt_ms):
    # um slightly different json shape
    if random.random() < 0.5:
        data = {
            'timestamp': dt.isoformat() + 'Z',
            'ip': ip,
            'method': method,
            'path': path,
            'status': status,
            'response_time': f'{rt_ms:.0f}ms',
        }

    else:
        data = {
            'ts': int(dt.timestamp()),
            'remote_addr': ip,
            'verb': method,
            'url': path,
            'status_code': status,
            'duration': f'{rt_ms / 1000:.3f}s',
        }

    return json.dumps(data)


def generate(n_lines, out_path):
    dt = datetime.fromtimestamp(1710000000)

    with open(out_path, 'w') as f:
        for _ in range(n_lines):
            dt += timedelta(
                seconds=random.uniform(0.005, 1.5)
            )

            r = random.random()

            if r < 0.01:
                f.write('java.lang.RuntimeException: boom\n')
                f.write('\tat app.server.Handler.handle(Handler.java:42)\n')
                continue

            if r < 0.07:
                f.write(random.choice(_BAD_LINES) + '\n')
                continue

            if r < 0.10:
                ip = random.choice(ALL_IPS)
                method = random.choice(METHODS)
                path = random_path()
                status = random.choice(_STATUS_POOL)
                rt = random_rt_ms()

                f.write(
                    json_line(
                        dt,
                        ip,
                        method,
                        path,
                        status,
                        rt
                    ) + '\n'
                )

                continue

            if random.random() < 0.04:
                ip = random.choice(BAD_IPS)

                status = random.choices(
                    [401, 403, 404, 500],
                    weights=[4, 3, 2, 1]
                )[0]

            else:
                ip = random.choice(NORMAL_IPS)
                status = random.choice(_STATUS_POOL)

            method = random.choice(METHODS)
            path = random_path()
            rt = random_rt_ms()

            f.write(
                normal_line(
                    dt,
                    ip,
                    method,
                    path,
                    status,
                    rt
                ) + '\n'
            )

    print(f'wrote {n_lines} lines -> {out_path}')


def main():
    parser = argparse.ArgumentParser(
        description='generate test log data'
    )

    parser.add_argument(
        '--lines',
        type=int,
        default=5000,
        metavar='N',
        help='number of lines to generate'
    )

    parser.add_argument(
        '--out',
        default='test.log',
        metavar='FILE',
        help='output file path'
    )

    args = parser.parse_args()

    generate(args.lines, args.out)


if __name__ == '__main__':
    main()