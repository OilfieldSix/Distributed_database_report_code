from pathlib import Path
import collections, csv, json, gzip, tarfile, re
def readcsv(p):
    with Path(p).open(encoding='utf-8-sig') as stream:
        return list(csv.DictReader(stream))
base=Path('phase2/results')
rows=readcsv(base/'formal_runs.csv')
delta=readcsv(base/'formal_comparison.csv')
assert len(rows)==12
groups={'A':[],'B':[]}
calls=collections.defaultdict(dict)
hashpaths=collections.defaultdict(dict)
focus=['array_append','array_sort','array_positions','array_prepend','array_reverse','array_cat','array_replace','array_remove','ExecEvalScalarArrayOp','ExecEvalHashedScalarArrayOp']
for r in rows:
    name=r['run']
    folder=(Path('lab/results') if name.startswith('A') else base)/name
    hits=set()
    denom=set()
    with gzip.open(folder/'coverage.info.gz','rt') as stream:
        for s in stream:
            if s.startswith('SF:'): src=s.strip().split('/src/backend/')[1]
            if s.startswith('DA:'):
                line,ct,*_=s[3:].split(',');loc=(src,int(line))
                denom.add(loc)
                if int(ct):hits.add(loc)
                if loc in [('optimizer/util/clauses.c',2363),('optimizer/util/clauses.c',2396),('optimizer/util/clauses.c',2402),('executor/execExpr.c',1345)]:
                    hashpaths[f'{src}:{line}'][name]=int(ct)
            elif s.startswith('FNDA:'):
                ct,fn=s.strip()[5:].split(',',1)
                if fn in focus:
                    assert name not in calls[fn]
                    calls[fn][name]=int(ct)
    if not groups['A']:all_lines=denom
    assert all_lines==denom and len(denom)==371091 and len(hits)==int(r['line_hits'])
    groups[name[0]].append(hits)
a,b=[set.union(*groups[k]) for k in 'AB']
gained=b-a
lost=a-b
always=set.intersection(*groups['B'])-a
assert len(a)==113101 and len(b)==115265 and len(gained)==2847 and len(lost)==683
freq=collections.Counter(sum(l in h for h in groups['B']) for l in gained)
files=collections.Counter(k[0] for k in always)
deltas=readcsv(base/'formal_changes.csv')
for state,changes in [('gained',gained),('lost',lost)]:
    assert changes=={(row['path'],int(row['location'])) for row in deltas if row['kind']=='line' and row['change']==state}
def summarize(record):
    return {k:[sum(v for n,v in d.items() if n.startswith(g)) for g in 'AB']+[sum(v>0 for n,v in d.items() if n.startswith('B'))] for k,d in record.items()}
assert len(always)==1085
with tarfile.open(base/'B_WHERE_101/sqlancer-logs.tar.gz') as z:
    q=z.extractfile('logs/postgres/database1-cur.log').read().decode(errors='replace').splitlines()[200]
    assert 'array_sort(array_append(ARRAY[0,1,0,0,-1,-1,-1,NULL]::bigint[], t2.c1::bigint))' in q
out=dict(frequency=freq,always_files=files,functions=summarize(calls),locations=summarize(hashpaths),sql=q,intersection=len(a&b))
Path('lab/document/evidence.json').write_text(json.dumps(out,indent=2))
print(json.dumps(out,ensure_ascii=False))

