# log-analyzer

A small CLI tool for analyzing web server logs. It handles mixed formats, malformed lines, and large files without crashing.

## Requirements

- Python 3.8+
- No external dependencies

## Run

```bash
python analyzer.py path/to/logfile.log
```

## Generate test data

```bash
python scripts/generate_logs.py
python analyzer.py test.log
```

Generate a larger file:

```bash
python scripts/generate_logs.py --lines 50000 --out big.log
```

The generator intentionally includes malformed and inconsistent lines:

- alternate timestamp formats
- JSON log entries
- missing status codes
- mixed response time units
- stack traces/partial writes
- extra trailing fields

## Report output

The analyzer prints:

- parse summary
- status code distribution
- slowest endpoints
- response time stats
- suspicious IPs
- anomaly counts

Example:

```text
=== log analysis: test.log ===

total lines     : 5,000
parsed ok       : 4,612
blank lines     : 41
malformed lines : 347

status distribution:
  200: 2,811 ##############################
  404:   291 ###
  500:   177 ##

suspicious ips:
  45.33.32.156    164 reqs    91 errors  55% error

anomalies:
  malformed lines     : 347
  json format lines   : 141
  missing status code : 98
```

## Supported formats

Example standard line:

```text
2024-03-15T14:23:01Z 192.168.1.42 GET /api/users 200 142ms
```

The parser handles:

- ISO 8601 timestamps
- `2024/03/15 14:23:01`
- `15-Mar-2024 14:23:01`
- unix epoch timestamps
- response times in `ms`, `s`, or bare millisecond values
- missing status codes (`-`)
- JSON-formatted log lines
- extra trailing fields after the core fields

Lines without timestamps are still checked for core fields.

## Notes

The file is processed line by line, so memory usage stays fairly stable even on large log files.

Everything uses the Python standard library. I avoided adding dependencies since the formats in the assessment could be handled with regex and simple parsing.