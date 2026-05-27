#!/usr/bin/env python3

import argparse


def analyze(filepath):
    with open(filepath, encoding='utf-8', errors='replace') as f:
        for line in f:
            pass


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