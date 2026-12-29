"""Cross-check completed runs, including the subset with clean SQLancer exits."""
import csv, gzip, re, tarfile
from pathlib import Path
from collections import Counter

base=Path(__file__).resolve().parent/'results'
def readtable(p):
    with p.open(encoding='utf-8-sig') as f:
        return list(csv.DictReader(f))

rows={r['run']:r for r in readtable(base/'runs.csv') if r['run'].startswith('A_')}
expected={f'A_{method}_{seed}' for method in ('NOREC','WHERE') for seed in (101,202,303)}
assert set(rows)==expected
normal=[n for n,r in rows.items() if not int(r['exit_code'])]
assert normal
lines,functions=set(),set()
totals=Counter()
for tag,row in rows.items():
    folder=base/tag
    assert (folder/'complete').is_file()
    assert int(row['elapsed_s'])>=1800 and int(row['checks'])>0
    assert int(row['budget_s'])==1800 and '--num-statement-kind-retries 20' in (folder/'options.txt').read_text()
    assert '--num-threads 1' in (folder/'options.txt').read_text()
    trace=(folder/'console.log').read_text(errors='replace')
    assert re.search(r'COURSE_RESULT checks='+row['checks']+r' .* rc='+row['exit_code'],trace)
    with tarfile.open(folder/'sqlancer-logs.tar.gz') as t:
        assert t.getnames()
        for f in t:
            if f.isfile() and f.name.endswith('.log') and not f.name.endswith('-cur.log'):
                (folder/f'alert-{Path(f.name).name}').write_bytes(t.extractfile(f).read())
    with gzip.open(folder/'coverage.info.gz','rt') as f:
        for s in f:
            if s.startswith('SF:'): src=s.strip()[3:]
            elif s.startswith('DA:'):
                number,count,*_=s.strip()[3:].split(',')
                if int(count)>0 and tag in normal: lines.add((src,number))
            elif s.startswith('FNDA:'):
                count,function=s.strip()[5:].split(',',1)
                if int(count)>0 and tag in normal: functions.add((src,function))
    timeouts=0
    with gzip.open(folder/'postgres.csv.gz','rt',errors='replace',newline='') as log:
        csv.field_size_limit(64*1024*1024)
        for record in csv.reader(log):
            if record[12]=='57014':
                totals[record[13]]+=1
                timeouts+=1
            if record[11] in ('PANIC','FATAL') or record[12].startswith('XX'):
                totals['serious']+=1
            if record[11]=='ERROR':
                totals['ERROR']+=1
            if record[11]=='LOG' and ('was terminated by signal' in record[13] or 'reinitializing' in record[13]):
                totals['unexpected_server_exit']+=1
    print(tag, 'timeouts/cancellations', timeouts)
assert totals['ERROR']==sum(int(row['server_errors']) for row in rows.values())
print('Server events',totals)
print('Clean runs',normal)
print('Clean only',len(lines),len(functions),round(100*len(lines)/int(row['lines_total']),4),round(100*len(functions)/int(row['functions_total']),4))
print('All runs', {k:sum(int(r[k]) for r in rows.values()) for k in ('checks','databases','server_errors','alert_logs','mismatch_logs','fatal_panic_or_XX')})
