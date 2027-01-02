"""Draft, not cleaned up and not tested. Argument: a quoted glob of the subagent transcripts (*.jsonl)."""

import json,glob,datetime,collections,re
D=lambda s:datetime.datetime.fromisoformat(s.replace('Z','+00:00'))
iv=[];tot=collections.Counter();cnt=collections.Counter();tests=collections.Counter();tdur=collections.Counter();perstory={}
dur=lambda s:sum(int(a)*{'h':3600,'m':60,'s':1}[u] for a,u in re.findall(r'(\d+)(h|m|s)(?!s)',s))
example=[]
for f in glob.glob(__import__("sys").argv[1]):
    raw=[json.loads(x) for x in open(f)]
    L=[x for x in raw if x.get('timestamp')]
    if not L or L[-1]['timestamp']<'2026-12-27T20:11': continue
    code={};use={}
    for l in L:
        cc=(l.get('message') or {}).get('content')
        if not isinstance(cc,list): continue
        for b in cc:
            if b.get('type')=='tool_use' and b.get('name')=='REPL': use[b['id']]=b['input'].get('code','')
            if b.get('type')=='tool_result':
                c=b.get('content'); 
                t=c if isinstance(c,str) else ' '.join(x.get('text','') for x in c if isinstance(x,dict)) if isinstance(c,list) else ''
                m=re.search(r'dispatched #(\d+)',t)
                if m and b['tool_use_id'] in use: code[m.group(1)]=use[b['tool_use_id']]
                for m in re.finditer(r'kind="repl-eval" at="([^"]+)" eval="(\d+)" ms="(\d+)"(.*?)</event>',t,re.S):
                    at,ev,ms,body=m.groups();s=code.get(ev,'');ms=int(ms)/1000
                    h='heavy' in s.lower() or 'HV' in s or (ms>60 and 'gh run' not in s)
                    kind='heavy-test' if h and 'dotnet test' in s else 'heavy-build' if h and 'dotnet build' in s else 'heavy-other' if h else 'light'
                    tot[kind]+=ms;cnt[kind]+=1
                    if h:
                        el=sum(int(a)*60+float(b2) for a,b2 in re.findall(r'Time Elapsed 00:(\d+):([\d.]+)',body))
                        td=sum(dur(x) for x in re.findall(r'duration: ([^\n\\]+)',body))
                        tot['  measured build']+=el;tot['  measured test']+=td;cnt['  measured build']+=len(re.findall('Time Elapsed',body))
                        cnt['  measured test']+=len(re.findall(r'duration: ',body))
                        iv.append((D(at)-datetime.timedelta(seconds=ms),D(at)))
print({k:(cnt[k],round(v/60)) for k,v in tot.items()})
iv.sort();u=0;e=None;ov=0
for a,b in iv:
    if e is None or a>e: u+=(b-a).total_seconds();e=b
    elif b>e: ov+=(e-a).total_seconds();u+=(b-e).total_seconds();e=b
    else: ov+=(b-a).total_seconds()
print('union min',round(u/60),'overlap min (two agents want the lock)',round(ov/60),'n',len(iv))
