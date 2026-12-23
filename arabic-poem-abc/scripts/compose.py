#!/usr/bin/env python3
"""Turn a phrase-level song sheet into a YuE2 native-dialect ABC file and check it.
usage: compose.py song.txt lyrics.txt -o OUTDIR [--max 5:00] [--bpm 85-115]
Song sheet: see SKILL.md.  Units are 16th notes, 4/4. Render the ABC with abc2audio.py."""
import argparse,re,sys,os,statistics as st
from collections import Counter
sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)))
from syllabify import syllabify, letters

BAR=16
PC=dict(C=0,D=2,E=4,F=5,G=7,A=9,B=11)
ALT={'':0,'=':0,'#':1,'b':-1}
LABELS=('intro','verse','pre-chorus','chorus','bridge','interlude','outro')
DURS=(16,12,8,6,4,3,2,1)
NOTE=re.compile(r'^(\+?)([A-G])([#b=]?)(\d):(\d+)$')
FIFTHS={'C':0,'G':1,'D':2,'A':3,'E':4,'B':5,'F':-1,'Bb':-2,'Eb':-3,'Ab':-4,'Am':0,'Em':1,'Bm':2,'F#m':3,
        'C#m':4,'G#m':5,'Dm':-1,'Gm':-2,'Cm':-3,'Fm':-4,'Bbm':-5}

def read_song(path):
    head={}; ev=[]; secs=[]; cur=0; sec=None
    for ln,raw in enumerate(open(path,encoding='utf-8'),1):
        s=raw.split('//')[0].strip()
        if not s: continue
        if s.startswith('['):
            sec=s.strip('[]').lower()
            if sec not in LABELS: sys.exit(f'line {ln}: section [{sec}] not allowed; use one of {", ".join(LABELS)}')
            secs.append([sec,None]); continue
        m=re.match(r'^(title|bpm|key):\s*(.+)$',s)
        if m: head[m[1]]=m[2].strip(); continue
        m=re.match(r'^(v(\d+)|i):\s*(.*)$',s)
        if not m or sec is None: sys.exit(f'line {ln}: expected [section], vN: or i:  ->  {s}')
        voice='Ins' if m[1]=='i' else 'Vocal'; lineno=int(m[2]) if m[2] else None
        for tok in m[3].replace('|',' ').split():
            if tok.startswith('@'):
                target=int(round((float(tok[1:])-1)*4))%BAR
                cur+=(target-cur)%BAR; continue
            if tok.startswith('r:'): cur+=int(tok[2:]); continue
            n=NOTE.match(tok)
            if not n: sys.exit(f'line {ln}: bad token {tok!r} (want e.g. D4:2, +E4:4, Bb4:2, @4.5, r:4)')
            d=int(n[5]); alt=ALT[n[3]]
            if d<1: sys.exit(f'line {ln}: zero length note')
            ev.append(dict(v=voice,line=lineno,on=cur,d=d,step=n[2],alt=alt,oct=int(n[4]),
                           p=12*(int(n[4])+1)+PC[n[2]]+alt,mel=bool(n[1]),sec=len(secs)-1))
            if secs[-1][1] is None: secs[-1][1]=cur
            cur+=d
    return head,ev,secs,cur

def split(n):
    out=[]
    for d in DURS:
        while n>=d: out.append(d); n-=d
    return out

def total_bars(end):
    return -(-end//BAR)+1          # plus the closing full-bar rest that stops YuE2 cleanly

def to_abc(head,ev,secs,end):
    key=head.get('key','Dm')
    if key not in FIFTHS: sys.exit(f'key: {key!r} is not supported; use one of {", ".join(FIFTHS)}')
    f=FIFTHS[key]
    sig={c:1 for c in 'FCGDAEB'[:max(f,0)]}; sig.update({c:-1 for c in 'BEADGCF'[:max(-f,0)]})
    nbars=total_bars(end)
    starts=[0]
    for name,first in secs[1:]:
        starts.append(max(starts[-1],min(nbars-1,(first+BAR//2)//BAR if first is not None else starts[-1])))
    starts.append(nbars)
    def rest(n): return ''.join(f'z{d}' if d>1 else 'z' for d in split(n))
    def bar_text(voice,b):
        a,z=b*BAR,(b+1)*BAR; pos=a; out=''; touched=set()
        for e in ev:
            if e['v']!=voice or e['on']+e['d']<=a or e['on']>=z: continue
            s,t=max(a,e['on']),min(z,e['on']+e['d'])
            out+=rest(s-pos)
            # Mark every note that could be read differently by parsers that reset accidentals
            # per octave (ABC 2.1) versus per letter (YuE2 native).
            mark=''
            if e['alt']!=sig.get(e['step'],0) or e['step'] in touched:
                mark={1:'^',-1:'_',0:'='}[e['alt']]; touched.add(e['step'])
            nm=e['step'].lower() if e['oct']>=5 else e['step']
            nm+="'"*(e['oct']-5) if e['oct']>5 else ','*(4-e['oct']) if e['oct']<4 else ''
            parts=split(t-s)
            for i,d in enumerate(parts):
                tie=i<len(parts)-1 or e['on']+e['d']>t
                out+=mark+nm+(str(d) if d>1 else '')+('-' if tie else '')
            pos=t
        if not out: return None
        return out+rest(z-pos)
    def line(voice,a,z):
        out=''; n=0
        def flush():
            nonlocal out,n
            if n: out+=f'Z{n if n>1 else ""}|'; n=0
        for b in range(a,z):
            t=bar_text(voice,b)
            if t is None: n+=1
            else: flush(); out+=t+'|'
        flush()
        return out
    L=['X:1','T:','M:4/4','L:1/16',f"Q:1/4={int(head['bpm'])}",
       'V: Vocal clef=treble name="Vocal Melody" snm="Vocal"','V: Ins clef=treble name="Ins Melody" snm="Inst."',f'K:{key}']
    for i,(name,_) in enumerate(secs):
        a,z=starts[i],starts[i+1]
        if z<=a: continue
        L.append(f'% {name}')
        for g in range(a,z,4):                  # native dialect: at most 4 bars per line
            L+=['V: Vocal',line('Vocal',g,min(z,g+4)),'V: Ins',line('Ins',g,min(z,g+4))]
    return '\n'.join(L)+'\n'

def check(head,ev,secs,end,poem,maxs,lo,hi):
    err=[]; warn=[]; bpm=float(head['bpm']); secsl=total_bars(end)*BAR*15/bpm
    if bpm!=int(bpm): err.append('bpm must be a whole number')
    if lo and not lo<=bpm<=hi: err.append(f'bpm {bpm} outside {lo}-{hi}')
    if maxs and secsl>maxs: err.append(f'length {int(secsl//60)}:{int(secsl%60):02d} exceeds the maximum by {secsl-maxs:.0f}s')
    V=[e for e in ev if e['v']=='Vocal']; I=[e for e in ev if e['v']=='Ins']
    order=[]; lines={}
    for e in V:
        if e['line'] not in lines: order.append(e['line']); lines[e['line']]=[]
        lines[e['line']].append(e)
    if order!=list(range(1,len(poem)+1)):
        err.append(f'poem lines must appear once each, in order. missing={sorted(set(range(1,len(poem)+1))-set(order))} got={order}')
    info=[]
    for n in order:
        if not 1<=n<=len(poem): continue
        syl=syllabify(poem[n-1]); notes=lines[n]; groups=[]
        for e in notes:
            if e['mel'] and groups: groups[-1].append(e)
            else: groups.append([e])
        if len(groups)!=len(syl):
            err.append(f'L{n:02d}: {len(syl)} syllables but {len(groups)} syllable notes ({"".join(s[1] for s in syl)}; {" ".join(s[0] for s in syl)})')
            continue
        lengths=[sum(e['d'] for e in g) for g in groups]
        info.append(dict(n=n,text=re.sub('[\u064b-\u0652]','',poem[n-1]),syl=syl,len=lengths,notes=notes,
            rh=tuple(lengths),mel=tuple(e['p'] for e in notes),start=notes[0]['on']%BAR,sec=secs[notes[0]['sec']][0]))
    if not info: return err,warn,secsl
    def same(k,label,limit):
        seen={}
        for x in info:
            if x[k] in seen and seen[x[k]]['text']!=x['text']: warn.append(f'L{x["n"]:02d} copies the {label} of L{seen[x[k]]["n"]:02d}')
            seen.setdefault(x[k],x)
    same('rh','rhythm',0); same('mel','pitches',0)
    short=[l for x in info for l,s in zip(x['len'],x['syl']) if s[1]=='u']; long=[l for x in info for l,s in zip(x['len'],x['syl']) if s[1]!='u']
    if short and long and st.mean(long)/st.mean(short)<1.3: warn.append(f'long syllables are only {st.mean(long)/st.mean(short):.2f}x the short ones; the poetic metre is not audible')
    allL=[l for x in info for l in x['len']]; top=Counter(allL).most_common(1)[0][1]/len(allL)
    if top>.7: warn.append(f'{top:.0%} of syllables have the same length: grid-like')
    if len(info)>=6 and len({x['start'] for x in info})<3: warn.append('lines nearly always start on the same spot in the bar: use different pickups')
    iv=[abs(b['p']-a['p']) for x in info for a,b in zip(x['notes'],x['notes'][1:])]
    rep=sum(i==0 for i in iv)/len(iv); leap=sum(i>=5 for i in iv)/len(iv); step=sum(0<i<=2 for i in iv)/len(iv)
    if rep>.45: warn.append(f'{rep:.0%} repeated pitches: chant-like (good songs about 33%)')
    if leap>.15: warn.append(f'{leap:.0%} leaps of 4th or more: hard to sing (good songs about 5%)')
    if step<.35: warn.append(f'only {step:.0%} stepwise motion (good songs about 52%)')
    reg={}
    for x in info: reg.setdefault(x['sec'],[]).extend(e['p'] for e in x['notes'])
    if 'verse' in reg and 'chorus' in reg and st.mean(reg['chorus'])<st.mean(reg['verse'])+1.5: warn.append('chorus does not lift above the verse')
    if len(info)>=8:
        fin=Counter(int(x['notes'][-1]['p'])%12 for x in info).most_common(1)[0][1]/len(info)
        if fin>.6: warn.append(f'{fin:.0%} of lines end on the same note: every line sounds finished (good songs about 35%)')
    for a,b in zip(info,info[1:]):
        g=b['notes'][0]['on']-(a['notes'][-1]['on']+a['notes'][-1]['d'])
        if g<2: warn.append(f'no breath between L{a["n"]:02d} and L{b["n"]:02d}')
    ps=[e['p'] for e in V]
    if min(ps)<55 or max(ps)>84: warn.append('vocal goes outside G3-C6')
    if max(ps)-min(ps)>21: warn.append(f'vocal range {max(ps)-min(ps):.0f} semitones is too wide')
    if max(ps)-min(ps)<10: warn.append('vocal range is narrow (under 10 semitones)')
    share=sum(e['d'] for e in I)/end
    if not .12<=share<=.5: warn.append(f'instrumental melody fills {share:.0%} of the song (aim 20-40%)')
    return err,warn,secsl

def main():
    a=argparse.ArgumentParser(); a.add_argument('song'); a.add_argument('lyrics'); a.add_argument('-o','--out',default='.')
    a.add_argument('--max'); a.add_argument('--bpm'); x=a.parse_args()
    head,ev,secs,end=read_song(x.song)
    if 'bpm' not in head or not ev: sys.exit('song sheet needs bpm: and notes')
    poem=[l.strip() for l in open(x.lyrics,encoding='utf-8') if l.strip() and not l.strip().startswith('[') and letters(l)]
    maxs=None
    if x.max:
        p=x.max.split(':'); maxs=int(p[0])*60+(int(p[1]) if len(p)>1 else 0)
    lo,hi=(map(float,x.bpm.split('-')) if x.bpm else (None,None))
    err,warn,secsl=check(head,ev,secs,end,poem,maxs,lo,hi)
    os.makedirs(x.out,exist_ok=True)
    name=re.sub(r'[^\w-]+','_',head.get('title','song')).strip('_') or 'song'
    open(f'{x.out}/{name}.abc','w',encoding='utf-8',newline='\n').write(to_abc(head,ev,secs,end))
    print(f'wrote {x.out}/{name}.abc   length {int(secsl//60)}:{int(secsl%60):02d}   lines {len(poem)}')
    for e in err: print('ERROR  ',e)
    for w in warn: print('WARNING',w)
    if not err and not warn: print('all checks passed')
    sys.exit(1 if err else 0)
if __name__=='__main__': main()
