#!/usr/bin/env python3

import re
import argparse


_CORE = re.compile(
    r'(\d{1,3}(?:\.\d{1,3}){3})\s+'
    r'([A-Z]+)\s+'
    r'(\S+)\s+'
    r'(\d{3}|-)\s*'
    r'(\d+(?:\.\d+)?(?:ms|s)?)?'
)


def parse_line(line):
    line = line.strip()

    if not line:
        return None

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