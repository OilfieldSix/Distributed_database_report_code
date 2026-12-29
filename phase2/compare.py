"""Compare equal-time runs by exact backend source location, with no double counting."""
from pathlib import Path
import csv, re, gzip, sys, tarfile, statistics
from collections import Counter

root=Path(__file__).resolve().parent
formal='--formal' in sys.argv
out=root/'results'
stem='formal' if formal else 'pilot'
seeds=[101,202,303] if formal else [719]
budget=1800 if formal else 300
targets=['utils/adt/arrayfuncs.c','utils/adt/array_userfuncs.c','utils/adt/array_selfuncs.c']
all_lines=set()
all_functions=set()
def save(file,fields,rows):
    with (out/(stem+'_'+file+'.csv')).open('w',encoding='utf-8-sig',newline='') as stream:
        writer=csv.writer(stream)
        writer.writerow(fields.split())
        writer.writerows(rows)
def cov(folder):
    lines=set(); funcs=set(); covered=set(); called=set()
    with gzip.open(folder/'coverage.info.gz','rt') as f:
        for l in f:
            if l.startswith('SF:'):
                filename=l.strip().split('/src/backend/')[1]
            elif l.startswith('DA:'):
                num,count,*_=l[3:].split(',')
                key=(filename,int(num))
                lines.add(key)
                if int(count)>0: covered.add(key)
            elif l.startswith('FNDA:'):
                count,name=l.strip()[5:].split(',',1)
                key=(filename,name)
                funcs.add(key)
                if int(count)>0: called.add(key)
    if not all_lines:
        all_lines.update(lines);all_functions.update(funcs)
    assert (len(lines),len(funcs))==(371091,19403) and all_lines==lines and all_functions==funcs,folder
    return covered,called
def pct(n,d):
    return round(100*n/d,4)
def metrics(folder):
    assert (folder/'complete').is_file(),folder
    method,seed,seconds,t0,t1,rc=(folder/'timing.txt').read_text().strip().split()
    assert int(seconds)==budget and int(t1)-int(t0)>=budget and int(rc) in (0,1)
    cmd=(folder/'options.txt').read_text().strip()
    assert '--num-threads 1' in cmd and '--num-statement-kind-retries 20' in cmd
    console=(folder/'console.log').read_text(errors='replace')
    checks=int(re.search(r'COURSE_RESULT checks=(\d+)',console)[1])
    m=re.search(r'ARRAY_STATS eligible=(\d+) generated=(\d+) completed=(\d+)',console)
    arr=list(map(int,m.groups())) if m else [0,0,0]
    if '--array-percent 15' in cmd:
        assert arr[0]>=arr[1]>=arr[2]>0 and checks>=arr[2],(folder,arr)
    else:
        assert not m
    with (folder/'sqlstate.csv').open(encoding='utf-8-sig') as f:
        states=list(csv.DictReader(f))
    severe=sum(int(r['count']) for r in states if r['severity'] in ('FATAL','PANIC') or r['sqlstate'].startswith('XX'))
    cancels=sum(int(r['count']) for r in states if r['sqlstate']=='57014')
    alerts=0
    with tarfile.open(folder/'sqlancer-logs.tar.gz') as t:
        for e in t:
            if e.isfile() and e.size and re.search(r'/database[0-9]+\.log$',e.name):
                alerts+=1
                content=t.extractfile(e).read()
                if folder.parent==out:(folder/('alert-'+Path(e.name).name)).write_bytes(content)
                print(folder.name,content[:135])
    lh,fh=cov(folder)
    rows.append([folder.name,method,seed,seconds,rc,checks,*arr,len(lh),pct(len(lh),len(all_lines)),len(fh),pct(len(fh),len(all_functions)),cancels,severe,alerts])
    return lh,fh,cmd,checks
def diff(name,a,b):
    la,fa=a;lb,fb=b
    for file in ['backend',*targets]:
        x,y=la,lb
        n=len(all_lines)
        if file!='backend':
            x={v for v in la if v[0]==file}; y={v for v in lb if v[0]==file}
            n=sum(v[0]==file for v in all_lines)
        byfile.append([name,file,n,len(x),len(y),len(y-x),len(x-y),len(y)-len(x),pct(len(y)-len(x),n)])
    change=[name,len(la),len(lb),len(lb-la),len(la-lb),len(lb)-len(la),pct(len(lb)-len(la),len(all_lines)),len(fa),len(fb),pct(len(fb)-len(fa),len(all_functions))]
    comparisons.append(change)
    print(change)
rows=[];comparisons=[];byfile=[];checks_by=Counter()
union={k:[set(),set()] for k in 'AB'}
for method in ['WHERE','NOREC']:
    subset={k:[set(),set()] for k in 'AB'}
    for seed in seeds:
        pathA=(root.parent/'lab/results'/f'A_{method}_{seed}') if formal else out/f'control_{method}'
        pathB=out/(f'B_{method}_{seed}' if formal else f'pilot_{method}')
        a=metrics(pathA);b=metrics(pathB)
        assert a[2]+' --array-percent 15'==b[2]
        diff(f'{method}_{seed}',a[:2],b[:2])
        for group,data in [('A',a),('B',b)]:
            checks_by[group]+=data[3]
            for i in range(2):
                union[group][i].update(data[i]);subset[group][i].update(data[i])
    if formal:diff(method+'_union',subset['A'],subset['B'])
diff('combined',union['A'],union['B'])
save('runs','run oracle initial_seed seconds exit_code checks eligible generated completed line_hits line_pct function_hits function_pct canceled fatal_panic_XX alerts',rows)
save('comparison','pair A_lines B_lines gained lost net delta_pp A_functions B_functions function_delta_pp',comparisons)
save('files','pair file total A_lines B_lines gained lost net delta_pp',byfile)
changes=[]
for i in (0,1):
    a,b=union['A'][i],union['B'][i]
    for side,changeset in [('gained',b-a),('lost',a-b)]:
        changes.extend([side,'line' if i==0 else 'function',path,value] for path,value in sorted(changeset))
save('changes','change kind path location',changes)
print('checks',checks_by,'generated',sum(r[7] for r in rows),'completed',sum(r[8] for r in rows))
for row in byfile[-3:]:print(row)
for col in ['ExecEvalHashedScalarArrayOp','ExecEvalScalarArrayOp']:
    print(col, {g:any(v[1]==col for v in union[g][1]) for g in 'AB'})

