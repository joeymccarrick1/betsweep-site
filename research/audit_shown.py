"""Every graded frozen leg, re-scored as the site shows it (calib.shown): calibration by bucket, market, week and edge, against FanDuel.
Run from the generators folder with the sheet mirror in ./in:  python3 research/audit_shown.py   (12/1, the platform brief section 5)"""
import json, math, collections, sys
sys.path.insert(0, __import__('os').path.join(__import__('os').path.dirname(__import__('os').path.abspath(__file__)), '..')); import calib
V=json.load(open('in/legsnaps.json'))['values']; H=V[0]; I={h:i for i,h in enumerate(H)}
L=[]
for r in V[1:]:
    r=r+['']*(len(H)-len(r))
    if r[I['Result']] not in ('HIT','MISS'): continue
    try:
        raw=float(r[I['Raw model %']] or r[I['Model % (hist-adj)']]); bk=float(r[I['Book implied %']]); m=r[I['Market']]
        ln=float(r[I['Line (X+)']]) if r[I['Line (X+)']] else None; pj=float(r[I['Projection']]) if r[I['Projection']] else None
        L.append(dict(w=int(r[I['Week']]), m=m, o=float(r[I['FanDuel odds']]), raw=raw, bk=bk, y=1 if r[I['Result']]=='HIT' else 0, sh=calib.shown(raw,bk,m,line=ln,proj=pj), ln=ln, pj=pj, pl=r[I['Player']]))
    except Exception as e: pass
def ll(S,k): return -sum(math.log(min(max(x[k],1e-4),1-1e-4)) if x['y'] else math.log(min(max(1-x[k],1e-4),1-1e-4)) for x in S)/len(S)
def br(S,k): return sum((x[k]-x['y'])**2 for x in S)/len(S)
# the book's implied has the margin in it: a fair comparison also needs a de-vigged book. One-sided: scale by the average overround fitted per market on OTHER weeks (hit/implied)
def line(nm,S):
    if not S: return
    print(f"{nm:22s} n={len(S):5d} shown {sum(x['sh'] for x in S)/len(S)*100:5.1f} hit {sum(x['y'] for x in S)/len(S)*100:5.1f} gap {(sum(x['y'] for x in S)-sum(x['sh'] for x in S))/len(S)*100:+5.1f} | ll shown {ll(S,'sh'):.4f} book {ll(S,'bk'):.4f} raw {ll(S,'raw'):.4f} | brier shown {br(S,'sh'):.4f} book {br(S,'bk'):.4f}")
line('ALL',L)
print('-- shown bucket')
for lo,hi in ((0,.2),(.2,.3),(.3,.4),(.4,.5),(.5,.6),(.6,.7),(.7,.8),(.8,1.01)): line(f'{lo:.1f}-{hi:.1f}',[x for x in L if lo<=x['sh']<hi])
print('-- market')
for m,c in collections.Counter(x['m'] for x in L).most_common(): line(m,[x for x in L if x['m']==m])
print('-- market x weeks 11-12 only (after the last tune)')
for m,c in collections.Counter(x['m'] for x in L).most_common(): line(m,[x for x in L if x['m']==m and x['w']>=11])
print('-- week'); 
for w in sorted({x['w'] for x in L}): line(f'week {w}',[x for x in L if x['w']==w])
print('-- shown edge vs price (shown - book): hit vs break-even')
for lo,hi in ((-1,-.05),(-.05,-.02),(-.02,0),(0,.02),(.02,.05),(.05,1)):
    S=[x for x in L if lo<=x['sh']-x['bk']<hi]
    if S:
        roi=sum(((x['o']/100 if x['o']>0 else 100/-x['o']) if x['y'] else -1) for x in S)/len(S)
        print(f"  {lo:+.2f}..{hi:+.2f} n={len(S):5d} shown {sum(x['sh'] for x in S)/len(S)*100:5.1f} book {sum(x['bk'] for x in S)/len(S)*100:5.1f} hit {sum(x['y'] for x in S)/len(S)*100:5.1f} ROI {roi*100:+6.1f}% by week: "+' '.join(f"{sum(((x['o']/100 if x['o']>0 else 100/-x['o']) if x['y'] else -1) for x in S if x['w']==w)/max(1,sum(1 for x in S if x['w']==w))*100:+.0f}" for w in range(6,13)))
json.dump(L,open('/tmp/legs_shown.json','w'))
