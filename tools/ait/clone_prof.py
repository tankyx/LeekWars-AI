"""clone_prof.py <fights dir> <results_*_all.json> <out.json>: per-opponent habits from tournament fights -> pool clone params.

Reads each real opponent's side of our fights (data/ait/r6n4/f/*.json from the round 6 official night): how often it
shields / buffs / heals when ready, at what life it heals, whether it casts its damage buff far from us, whether it fires
into our shield unbuffed, its attack range, whether it backs off after firing, its TP mix. Writes {farmer: profile + P}
where P drives V10/ab/pool_bot.py STYLE='clone' (tools/ait/pool.py --clones out.json:farmer,...).
Item names / costs / cooldowns come from data/ait/data_all.json; the shield / buff / heal chips are found by effect type."""
import json,glob,collections,sys
it=json.load(open('data/ait/data_all.json'))['data']
def tab(k):
    v=it[k]; v=v.values() if isinstance(v,dict) else v; return {x['template']:x['name'] for x in v}
CT=tab('chips'); WT=tab('weapons')
def items(k):
    v=it[k]; return list(v.values() if isinstance(v,dict) else v)
CD={}; COST={}; ROLE={}
for x in items('chips')+items('weapons'):
    ty={e['id'] for e in x.get('effects') or []}   # effect type = 'id' in this file
    if ty & {1,13}: COST[x['name']]=x.get('cost') or 0
    elif ty & {5,6}: ROLE[x['name']]='helmet'; CD[x['name']]=max(1,x.get('cooldown') or 1)
    elif ty & {2}: ROLE[x['name']]='bandage'; CD[x['name']]=max(1,x.get('cooldown') or 1)
    elif ty & {3,4,38,39,40}: ROLE[x['name']]='protein'; CD[x['name']]=max(1,x.get('cooldown') or 1)
R=json.load(open(sys.argv[2])); pos={r['farmer']:r['position'] for r in R['rows']}
W=18
def xy(c):
    row,xr=divmod(c,2*W-1); y=row-xr%W; return (c-(W-1)*y)//W,y
def dist(a,b):
    (xa,ya),(xb,yb)=xy(a),xy(b); return abs(xa-xb)+abs(ya-yb)
FILES=glob.glob(sys.argv[1].rstrip('/')+'/*.json')
CAST=set()            # the kit = items cast in these fights (a chip nobody carries would always look 'ready')
for p in FILES:
    for a in json.load(open(p))['fight']['data']['actions']:
        if a[0]==12: CAST.add(CT.get(a[1]))
ROLE={k:v for k,v in ROLE.items() if k in CAST}
OUR_REACH=10          # our MP + our machine gun range: where it ends a turn out of our strike
P=collections.defaultdict(collections.Counter); RES=collections.defaultdict(collections.Counter); NAME={}
for p in FILES:
    d=json.load(open(p)); ft=d['fight']; D=ft['data']; A=D['actions']
    us=[l for l in D['leeks'] if l.get('farmer')==18035][0]; th=[l for l in D['leeks'] if l['team']!=us['team']][0]
    fm=th['farmer']; NAME[fm]=th['name']; ids={us['id']:'u',th['id']:'e'}
    RES[fm]['WDL'[0 if ft['winner']==us['team'] else 1 if ft['winner']==0 else 2]]+=1
    ps={l['id']:l['cellPos'] for l in D['leeks']}; MX=float(th.get('life') or 207); life={us['id']:float(us.get('life') or 207),th['id']:MX}
    last=collections.defaultdict(lambda:-99); nt=collections.Counter(); cur=None; held={}
    st=None   # per enemy turn state
    def close():
        if st is None: return
        c=P[fm]; c['turns']+=1
        threat = st['d0'] <= 11
        for k in ('helmet','protein','bandage'):
            if st['rdy_'+k]:
                c['rdy_%s'%k]+=1; c['use_%s'%k]+= st['cast_'+k]
                if threat: c['rdyT_%s'%k]+=1; c['useT_%s'%k]+=st['cast_'+k]
        if st['rdy_bandage'] and st['miss']>=30: c['hurt_rdy']+=1; c['hurt_heal']+=st['cast_bandage']
        if st['cast_bandage']: c['heal_lf']+=st['lf']; c['heals']+=1
        if st['cast_protein'] and st['d0']>12: c['prot_far']+=1
        if st['cast_protein']: c['prot']+=1; c['prot_att']+= st['att']>0
        if st['d0']<=10:
            k='%s%s'%('H' if st['uh'] else '-','P' if st['pp'] or st['cast_protein'] else '-')
            c['near_'+k]+=1; c['natt_'+k]+= st['att']>0
        if st['att']>0:
            c['att_turns']+=1; c['att_d']+=st['ad']; c['att_n']+=1
            c['kite']+= st['dend']>st['ad']
            c['dend']+=st['dend']
        if st['att']==0 and st['d0']<=16:
            c['idle_near']+=1; c['idle_out']+= st['dend']>OUR_REACH
        for k,v in st['tp'].items(): c['tp_'+k]+=v
        c['d_end_all']+=st['dend']; c['mv']+=st['mv']
    for a in A:
        if a[0]==7:
            close(); st=None; cur=a[1]; nt[cur]+=1
            if cur==th['id']:
                n=nt[cur]; e=th['id']; u=us['id']
                st=dict(dend=dist(ps[u],ps[e]),d0=dist(ps[u],ps[e]),lf=life[e]/MX,miss=MX-life[e],uh=any(nt[u]-last[(u,nm_)]<=1 for nm_,r_ in ROLE.items() if r_=='helmet'),
                        pp=any(n-last[(e,nm_)]<=1 for nm_,r_ in ROLE.items() if r_=='protein'),att=0,ad=0,mv=0,tp=collections.Counter())
                for k in ('helmet','protein','bandage'): st['rdy_'+k]=any(n-last[(e,nm_)]>=CD[nm_] for nm_,r_ in ROLE.items() if r_==k); st['cast_'+k]=0
        elif a[0]==10:
            ps[a[1]]=a[2]
            if st is not None and a[1]==th['id']: st['mv']+=len(a[3]); st['dend']=dist(ps[us['id']],ps[th['id']])
        elif a[0]==13: held[cur]=a[1]
        elif a[0] in (12,16) and cur in ids:
            nm=CT.get(a[1]) if a[0]==12 else WT.get(held.get(cur))
            if nm in ROLE: last[(cur,nm)]=nt[cur]
            if st is not None and cur==th['id']:
                if nm in ROLE: st['cast_'+ROLE[nm]]=1
                if nm in COST:
                    st['att']+=1; st['ad']=dist(ps[us['id']],ps[th['id']]); st['tp'][nm]+=COST[nm]
                    st['dend']=st['ad']
        elif a[0]==101 and a[1] in life: life[a[1]]-=a[2]
        elif a[0]==103 and a[1] in life: life[a[1]]=min(MX if a[1]==th['id'] else 1e9,life[a[1]]+a[2])
    close()
out={}
for fm,c in P.items():
    r=RES[fm]; n=sum(r.values())
    f=lambda a,b: round(c[a]/c[b],2) if c[b] else None
    tpt=sum(v for k,v in c.items() if k.startswith('tp_')) or 1
    out[fm]=dict(name=NAME[fm],rank=pos.get(fm),n=n,W=r['W'],D=r['D'],L=r['L'],
        helmetT=f('useT_helmet','rdyT_helmet'),helmet=f('use_helmet','rdy_helmet'),protT=f('useT_protein','rdyT_protein'),
        prot_far=f('prot_far','prot'),prot_att=f('prot_att','prot'),hurt_heal=f('hurt_heal','hurt_rdy'),heal_lf=f('heal_lf','heals'),
        att_bare=f('natt_--','near_--'),att_bareP=f('natt_-P','near_-P'),att_helm=f('natt_H-','near_H-'),att_helmP=f('natt_HP','near_HP'),
        att_d=f('att_d','att_n'),kite=f('kite','att_n'),hold=f('idle_out','idle_near'),mv=f('mv','turns'),
        mix={k[3:]:round(v/tpt,2) for k,v in c.items() if k.startswith('tp_')})
def params(o):
    g=lambda k,dv: dv if o.get(k) is None else o[k]
    hm='always' if g('helmet',0)>=0.85 else 'threat' if g('helmetT',0)>=0.5 else 'never'
    return dict(heal_th=round(min(0.9,max(0.4,g('heal_lf',0.5)+0.1)),2),helmet=hm,prot='sync' if g('prot_far',0)<=0.3 else 'cd',
                into_helm=g('att_helm',0)>=0.4,caution=g('hold',0)>=0.5,range=int(round(g('att_d',3))),kite=g('kite',0)>=0.5,mix=o['mix'])
for o in out.values(): o['P']=params(o)
json.dump(out,open(sys.argv[3],'w'),indent=0)
for fm,o in sorted(out.items(),key=lambda x:x[1]['rank'] or 999):
    if (o['rank'] or 999)<=60 and o['n']>=3: print(o)
