"""Summarize a PostgreSQL CSV log. Preserve all examples in the compressed original."""
from pathlib import Path
import collections, csv, gzip, sys

out = Path(sys.argv[1])
csv.field_size_limit(64 * 1024 * 1024)
counts = collections.Counter()
first = {}
with gzip.open(out/'postgres.csv.gz', 'rt', errors='replace', newline='') as log:
    for row in csv.reader(log):
        if len(row) < 20:
            raise ValueError(f'Invalid log record: {row[:3]}')
        key = tuple(row[11:13])
        counts[key] += 1
        first.setdefault(key, (row[13][:400], row[19][:500]))
with (out/'sqlstate.csv').open('w', encoding='utf-8-sig', newline='') as f:
    table = csv.writer(f)
    table.writerow(['severity','sqlstate','count','first_message','first_query'])
    for key, n in counts.most_common():
        table.writerow([*key, n, *first[key]])
