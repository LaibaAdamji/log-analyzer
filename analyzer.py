#!/usr/bin/env python3

import re
import argparse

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

def parse_line(line):
    line = line.strip()

    if not line:
        return None

    
    line = strip_timestamp(line)

    match = _CORE.match(line)

    if not match:
        return {'malformed': True}

    ip, method, path, status, rt = match.groups()

    return {
        'ip': ip,
        'method': method,
        'path': path,
        'status': status,
        'rt': rt,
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