"""Draft, not cleaned up and not tested. Argument: a quoted glob of the subagent transcripts (*.jsonl)."""

import json,os,glob,datetime,re,collections
rows=[]
for f in glob.glob(__import__("sys").argv[1]):
    try:
        L=[x for x in (json.loads(x) for x in open(f)) if x.get('timestamp')]
    except Exception as e: continue
    ts=[l.get('timestamp') for l in L if l.get('timestamp')]
    if not ts or ts[-1]<'2026-12-27T19:00': continue
    first=next((l for l in L if l.get('type')=='user'),None)
    c=first['message']['content'] if first else ''
    if not isinstance(c,str): c=json.dumps(c)
    m=re.search(r'#(\d{3})',c); 
    P=[datetime.datetime.fromisoformat(t.replace('Z','+00:00')) for t in ts]
    gaps=[(b-a).total_seconds() for a,b in zip(P,P[1:])]
    act=sum(g for g in gaps if g<600)
    heavy=0;hc=0;tools=collections.Counter()
    pend={}
    for l in L:
        mm=l.get('message') or {}
        cc=mm.get('content')
        if isinstance(cc,list):
            for b in cc:
                if b.get('type')=='tool_use':
                    s=json.dumps(b.get('input',{}))
                    tools[b.get('name')]+=1
                    pend[b['id']]=(l['timestamp'],'heavy.sh' in s)
                if b.get('type')=='tool_result' and b.get('tool_use_id') in pend:
                    t0,h=pend.pop(b['tool_use_id'])
                    d=(datetime.datetime.fromisoformat(l['timestamp'].replace('Z','+00:00'))-datetime.datetime.fromisoformat(t0.replace('Z','+00:00'))).total_seconds()
                    if h: heavy+=d;hc+=1
    out=sum((l.get('message') or {}).get('usage',{}).get('output_tokens',0) for l in L if l.get('type')=='assistant')
    mode='review' if 'review-core' in c[:3000] else ('fix' if 'medior' in f or 'follow-ups' in c else 'build')
    rows.append((m.group(1) if m else '?',mode,ts[0][5:16],ts[-1][5:16],round(act/60),round(heavy/60),hc,sum(tools.values()),out))
rows.sort(key=lambda r:r[2])
for r in rows: print(*r,sep='\t')

import collections as C
g=C.defaultdict(lambda:[0,0,0,0,0])
for r in rows:
    a=g[r[1]];a[0]+=1;a[1]+=r[4];a[2]+=r[5];a[3]+=r[6];a[4]+=r[8]
print('TOTAL mode n activeMin heavyMin heavyCalls outTok');[print(k,*v) for k,v in g.items()]
