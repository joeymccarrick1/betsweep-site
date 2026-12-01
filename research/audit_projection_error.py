"""Projection error from the graded frozen legs (each priced player-week: the sheet's projection against what he did): bias, median miss,
MAE against his season average, by week and by size of projection; team and opponent bias; and whether a straight-line correction
fitted on the other weeks helps the held-out week (12/1: slopes under 1 everywhere, passing about 0.55; gain too small and not in
every week, so nothing adopted).  python3 research/audit_projection_error.py  from the generators folder, sheet mirror in ./in"""
import json, math, collections, statistics as st
V=json.load(open('in/legsnaps.json'))['values']; H=V[0]; I={h:i for i,h in enumerate(H)}
seen={}; 
for r in V[1:]:
    r=r+['']*(len(H)-len(r))
    if r[I['Result']] not in ('HIT','MISS') or not r[I['Projection']] or r[I['Actual']]=='' : continue
    m=r[I['Market']]
    if m in ('Anytime TD','Longest Reception'): continue
    try: seen[(int(r[I['Week']]),r[I['Player']],m)]=dict(w=int(r[I['Week']]),pl=r[I['Player']],m=m,tm=r[I['Team']],opp=r[I['Opp']],pj=float(r[I['Projection']]),ac=float(r[I['Actual']]),avg=float(r[I['Season avg']]) if r[I['Season avg']] else None,g=int(float(r[I['Games']] or 0)))
    except Exception: pass
P=list(seen.values()); print('player-weeks with projection and actual:', len(P))
def row(nm,S):
    if len(S)<8: return
    e=[x['pj']-x['ac'] for x in S]; A=[x for x in S if x['avg'] is not None]
    mae=sum(abs(v) for v in e)/len(e); maeavg=sum(abs(x['avg']-x['ac']) for x in A)/len(A) if A else float('nan'); maeA=sum(abs(x['pj']-x['ac']) for x in A)/len(A) if A else float('nan')
    print(f"{nm:24s} n={len(S):4d} proj {sum(x['pj'] for x in S)/len(S):6.1f} actual {sum(x['ac'] for x in S)/len(S):6.1f} bias {sum(e)/len(e):+6.2f} median miss {st.median(e):+6.1f} | MAE {mae:6.2f} | same players: model {maeA:6.2f} vs season avg {maeavg:6.2f} ({(1-maeA/maeavg)*100:+.1f}%) | over-projected {sum(1 for v in e if v>0)/len(e)*100:4.1f}%")
for m in ('Passing Yards','Rushing Yards','Receiving Yards','Receptions'):
    S=[x for x in P if x['m']==m]; row(m,S)
    for w in range(6,13): row(f'   week {w}',[x for x in S if x['w']==w])
    # by projection size
    qs=sorted(x['pj'] for x in S); cut=[qs[len(qs)//3], qs[2*len(qs)//3]]
    row('   low third',[x for x in S if x['pj']<cut[0]]); row('   mid third',[x for x in S if cut[0]<=x['pj']<cut[1]]); row('   top third',[x for x in S if x['pj']>=cut[1]])
print('--- team bias, receiving yards + rushing yards (sum of proj - actual per player-week), teams with the largest')
T=collections.defaultdict(list)
for x in P:
    if x['m'] in ('Receiving Yards','Rushing Yards'): T[x['tm']].append((x['pj']-x['ac'])/max(x['pj'],1))
for tm,v in sorted(T.items(), key=lambda kv: -abs(sum(kv[1])/len(kv[1])))[:8]: print(f"  {tm} n={len(v)} mean relative miss {sum(v)/len(v)*100:+.0f}%  se {st.pstdev(v)/math.sqrt(len(v))*100:.0f}")
D=collections.defaultdict(list)
for x in P:
    if x['m'] in ('Receiving Yards','Rushing Yards','Passing Yards'): D[(x['opp'],x['m'])].append(x['pj']-x['ac'])
print('--- opponent bias (defences the model reads wrong), largest |mean miss| with n>=25')
for k,v in sorted(((k,v) for k,v in D.items() if len(v)>=25), key=lambda kv:-abs(sum(kv[1])/len(kv[1])))[:8]: print(f"  vs {k[0]} {k[1]} n={len(v)} mean miss {sum(v)/len(v):+.1f} se {st.pstdev(v)/math.sqrt(len(v)):.1f}")
print('=== can a simple straight-line correction (fitted on the other weeks) fix the low end? MAE on the held-out week')
for m in ('Passing Yards','Rushing Yards','Receiving Yards','Receptions'):
    S=[x for x in P if x['m']==m]; wins=0; tot0=tot1=n=0; out=[]
    for w in range(6,13):
        T=[x for x in S if x['w']!=w]; Hh=[x for x in S if x['w']==w]
        mx=sum(x['pj'] for x in T)/len(T); my=sum(x['ac'] for x in T)/len(T)
        b=sum((x['pj']-mx)*(x['ac']-my) for x in T)/sum((x['pj']-mx)**2 for x in T); a=my-b*mx
        e0=sum(abs(x['pj']-x['ac']) for x in Hh)/len(Hh); e1=sum(abs(a+b*x['pj']-x['ac']) for x in Hh)/len(Hh)
        r0=math.sqrt(sum((x['pj']-x['ac'])**2 for x in Hh)/len(Hh)); r1=math.sqrt(sum((a+b*x['pj']-x['ac'])**2 for x in Hh)/len(Hh))
        wins+= r1<r0; tot0+=r0*len(Hh); tot1+=r1*len(Hh); n+=len(Hh); out.append(f"{b:.2f}")
    print(f"  {m:16s} slope fitted each fold {' '.join(out)} | RMSE raw {tot0/n:.2f} -> corrected {tot1/n:.2f} | better in {wins} of 7 weeks")
