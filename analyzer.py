#!/usr/bin/env python3

import re
import argparse
import json
from turtle import rt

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
        'rt_ms': parse_rt(rt_raw),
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
        'rt_ms': rt,
    }


def analyze(filepath):
    with open(filepath, encoding='utf-8', errors='replace') as f:
        for line in f:
            parse_line(line)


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