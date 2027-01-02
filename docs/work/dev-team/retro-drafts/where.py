"""Draft, not cleaned up and not tested. Argument: a quoted glob of the subagent transcripts (*.jsonl)."""

import json,glob,datetime,collections,re
D=lambda s:datetime.datetime.fromisoformat(s.replace('Z','+00:00'))
by=collections.Counter();n=collections.Counter();cmd=collections.Counter();cn=collections.Counter();big=[];err=collections.Counter()
for f in glob.glob(__import__("sys").argv[1]):
    L=[x for x in (json.loads(x) for x in open(f)) if x.get('timestamp')]
    if not L or L[-1]['timestamp']<'2026-12-27T20:11': continue
    pend={}
    for l in L:
        cc=(l.get('message') or {}).get('content')
        if not isinstance(cc,list): continue
        for b in cc:
            if b.get('type')=='tool_use': pend[b['id']]=(l['timestamp'],b.get('name'),json.dumps(b.get('input',{})))
            if b.get('type')=='tool_result' and b.get('tool_use_id') in pend:
                t,nm,s=pend.pop(b['tool_use_id']); d=(D(l['timestamp'])-D(t)).total_seconds()
                if b.get('is_error'): err[nm]+=1
                if d>=1800: big.append((round(d/60),nm,f[-22:-6],t[5:16],s[:160])); continue
                by[nm]+=d;n[nm]+=1
                if nm in('Bash','REPL'):
                    k='heavy' if ('heavy.sh' in s or 'flock' in s) else 'sleep/wait' if re.search(r'sleep |tail -f|until |while ',s) else 'dotnet' if 'dotnet ' in s else 'other'
                    cmd[k]+=d;cn[k]+=1
print({k:(n[k],round(v/60)) for k,v in by.most_common(12)});print({k:(cn[k],round(v/60)) for k,v in cmd.items()});print('errors',err.most_common(6))
for b in sorted(big,reverse=True)[:8]: print(b)
