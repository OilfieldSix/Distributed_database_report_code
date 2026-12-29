"""Compute per-run coverage and unions by source location, never by adding percentages."""
import csv, gzip, re, statistics, tarfile
from pathlib import Path
from collections import Counter

root = Path(__file__).resolve().parent/'results'
all_lines, all_funcs = set(), set()
def load_cov(folder):
    lines, funcs, hit, called = set(), set(), set(), set()
    with gzip.open(folder/'coverage.info.gz', 'rt') as stream:
        for raw in stream:
            if raw.startswith('SF:'):
                path = raw.strip().split('/src/backend/')[1]
            elif raw.startswith('DA:'):
                n, count, *_ = raw.strip()[3:].split(',')
                k = (path, int(n))
                lines.add(k)
                if int(count)>0: hit.add(k)
            elif raw.startswith('FNDA:'):
                count, fname = raw.strip()[5:].split(',',1)
                k = (path,fname)
                funcs.add(k)
                if int(count)>0: called.add(k)
    if not all_lines:
        all_lines.update(lines)
        all_funcs.update(funcs)
    if lines!=all_lines or funcs!=all_funcs:
        raise ValueError(f'Coverage denominator changed in {folder}: lines {len(lines ^ all_lines)}, functions {len(funcs ^ all_funcs)}')
    return hit, called

def save(name, fields, rows):
    with (root/name).open('w',encoding='utf-8-sig',newline='') as f:
        w=csv.writer(f)
        w.writerow(fields)
        w.writerows(rows)

def pct(n,d):
    return round(n*100/d,4)

def by_module(data):
    return Counter(k[0].split('/')[0] for k in data)

idle, _ = load_cov(root/'idle')
rows, states, modules, alerts = [], Counter(), [], []
total = by_module(all_lines)
groups = {k:[set(),set()] for k in ['WHERE','NOREC','combined']}
for done in sorted(root.glob('*/complete')):
    folder = done.parent
    tag = folder.name
    oracle,seed,limit,start,end,rc = (folder/'timing.txt').read_text().split()
    elapsed=int(end)-int(start)
    hit,called=load_cov(folder)
    console=(folder/'console.log').read_text(errors='replace')
    match=re.search(r'COURSE_RESULT checks=(\d+) databases=(\d+) actions_ok=(\d+) actions_failed=(\d+)',console)
    checks,dbs,ok,failed=map(int,match.groups()) if match else (0,0,0,0)
    errors=Counter()
    with (folder/'sqlstate.csv').open(encoding='utf-8-sig') as f:
        for item in csv.DictReader(f):
            errors[item['severity'],item['sqlstate']] += int(item['count'])
    issues=mismatches=0
    if (folder/'sqlancer-logs.tar.gz').exists():
        with tarfile.open(folder/'sqlancer-logs.tar.gz') as tar:
            for entry in tar:
                if not entry.isfile() or not re.search(r'/[^/]+[0-9]+\.log$',entry.name) or not entry.size:
                    continue
                snippet=tar.extractfile(entry).read(32768).decode(errors='replace')
                mismatch=bool(re.search(r'result sets mismatch|counts mismatch',snippet,re.I))
                issues+=1
                mismatches+=int(mismatch)
                cause=next((s for s in snippet.splitlines() if 'Caused by:' in s),snippet.splitlines()[0])
                alerts.append([tag,entry.name,int(mismatch),cause[:600]])
    nerr=sum(n for (level,code),n in errors.items() if level=='ERROR')
    serious=sum(n for (level,code),n in errors.items() if level in ('PANIC','FATAL') or code.startswith('XX'))
    rows.append([tag,oracle,seed,limit,elapsed,rc,checks,dbs,ok,failed,len(hit),len(all_lines),pct(len(hit),len(all_lines)),len(called),len(all_funcs),pct(len(called),len(all_funcs)),len(hit-idle),issues,mismatches,nerr,serious])
    if tag.startswith('A_'):
        assert checks>0 and elapsed>=int(limit)
        states.update(errors)
        for group in [oracle,'combined']:
            groups[group][0].update(hit)
            groups[group][1].update(called)
    counts=by_module(hit)
    for mod,n in sorted(total.items()):
        modules.append([tag,mod,counts[mod],n,pct(counts[mod],n)])
save('runs.csv','run oracle seed budget_s elapsed_s exit_code checks databases actions_ok actions_failed lines_hit lines_total line_pct functions_hit functions_total function_pct extra_lines_vs_idle alert_logs mismatch_logs server_errors fatal_panic_or_XX'.split(),rows)
save('alerts.csv',['run','file','mismatch','example'],alerts)
save('baseline_sqlstates.csv',['severity','sqlstate','count'],[[*k,v] for k,v in states.most_common()])
summary=[]
for label,(hit,called) in groups.items():
    if not hit: continue
    sub=[r for r in rows if r[0].startswith('A_') and (label=='combined' or label==r[1])]
    summary.append([label,len(sub),sum(r[6] for r in sub),statistics.median(r[12] for r in sub),len(hit),len(all_lines),pct(len(hit),len(all_lines)),len(called),len(all_funcs),pct(len(called),len(all_funcs)),len(hit-idle),sum(r[17] for r in sub),sum(r[18] for r in sub)])
    counts=by_module(hit)
    for mod,n in sorted(total.items()):
        modules.append(['union_'+label,mod,counts[mod],n,pct(counts[mod],n)])
save('modules.csv',['run','module','lines_hit','lines_total','line_pct'],modules)
save('baseline.csv','group runs checks median_line_pct union_lines lines_total union_line_pct union_functions functions_total union_function_pct extra_lines_vs_idle alert_logs mismatch_logs'.split(),summary)
print(summary)
