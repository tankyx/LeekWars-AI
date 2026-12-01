import json,glob,time
def T(s): return time.mktime(time.strptime('2026-12-01 '+s,'%Y-%m-%d %H:%M:%S'))-time.timezone
CUTS=[('kit build',0,T('10:53:01')),('hold B',T('10:53:01'),T('11:55:00')),('hunter',T('11:55:00'),T('12:22:26')),('H3',T('12:22:26'),9e18)]
rows=[]
for D in ('r14test_all','r14test_holdb','r14test_hunt','r14test_h3'):
    for p in glob.glob('/home/ubuntu/LeekWars-AI/data/ait/%s/*.json'%D):
        d=json.load(open(p)); f=d['fight']; L=f['data']['leeks']
        u=[l['id'] for l in L if l.get('farmer')==18035 and not l.get('summon')][0]
        mains=[l['id'] for l in L if not l.get('summon')]; dead=[]
        kills=0
        for a in f['data']['actions']:
            if a[0]==5 and a[1] in mains: dead.append(a[1])
        alive=[m for m in mains if m not in dead]
        pl=len(mains)-dead.index(u) if u in dead else (1+len(alive))/2
        rows.append((f['date'],pl))
for name,a,b in CUTS:
    R=[r for r in rows if a<=r[0]<b]
    if R: print('%-10s n %2d  mean place %.2f  score %.3f  places %s'%(name,len(R),sum(p for _,p in R)/len(R),sum((10-p)/9 for _,p in R)/len(R),' '.join('%g'%p for _,p in sorted(R))))
