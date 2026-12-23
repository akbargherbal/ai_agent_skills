#!/usr/bin/env python3
"""Split vocalized Arabic verse into sung syllables.  u = short (CV), - = long (CVV / CVC), = overlong.
usage: python syllabify.py lyrics.txt   (lines in [brackets] are treated as section tags)"""
import sys,re
FATHA,DAMMA,KASRA,SUKUN,SHADDA='\u064e','\u064f','\u0650','\u0652','\u0651'
TF,TD,TK,DAGGER,MADDA='\u064b','\u064c','\u064d','\u0670','\u0653'
MARKS={FATHA,DAMMA,KASRA,SUKUN,SHADDA,TF,TD,TK,DAGGER,MADDA}
SUN=set('تثدذرزسشصضطظلن')

def letters(word):
    out=[]
    for ch in word:
        if ch in MARKS:
            if out: out[-1][1].add(ch)
        elif '\u0621'<=ch<='\u064a' and ch!='\u0640' or ch=='\u0671': out.append([ch,set()])
    return out

def syllabify(line):
    """-> list of [text, weight, word_index]"""
    syl=[]                      # [text, has_long_vowel, codas, word]
    def open_(t,long,w): syl.append([t,long,0,w])
    def close(c):
        if syl: syl[-1][0]+=c; syl[-1][2]+=1
    words=[w for w in line.split() if letters(w)]
    for wi,w in enumerate(words):
        L=letters(w); i=0
        if L and L[0][0] in 'اٱ' and not (L[0][1]&{MADDA}):       # hamzat al-wasl
            article = len(L)>1 and L[1][0]=='ل'
            if not syl:
                v='a' if article else ('u' if len(L)>2 and DAMMA in L[2][1] else 'i')
                open_('ʾ'+v,False,wi)
            i=1
            if syl and syl[-1][1] and article: syl[-1][1]=False     # long vowel shortens before al-
        while i<len(L):
            c,m=L[i]; nx=L[i+1] if i+1<len(L) else None
            if c=='آ': open_('ʾā',True,wi); i+=1; continue
            if c=='ا' and not m and nx and nx[0]=='ل' and i<=2 and L[i-1][0] in 'وفبك' and (
                    SUKUN in nx[1] or (not nx[1] and i+2<len(L) and SHADDA in L[i+2][1])):
                i+=1; continue                                      # wa-l..., bi-l...
            if c in 'اى' and not m:                                 # silent / already consumed
                i+=1; continue
            # assimilated (sun letter) or bare lam of the article
            if c=='ل' and not m and nx and SHADDA in nx[1] and nx[0] in SUN: i+=1; continue
            if SHADDA in m: close(c)
            if SUKUN in m: close(c); i+=1; continue
            vowel=next((v for k,v in ((FATHA,'a'),(DAMMA,'u'),(KASRA,'i'),(TF,'an'),(TD,'un'),(TK,'in'),(DAGGER,'ā')) if k in m),None)
            if vowel is None:
                if SHADDA in m: vowel='a'
                elif nx and nx[0] in 'اى' and not nx[1]: vowel='a'
                else: close(c); i+=1; continue
            long=False; coda=None
            if len(vowel)==2: vowel,coda=vowel[0],'n'
            elif vowel=='ā' or DAGGER in m: vowel,long='ā',True
            elif nx and not (nx[1]-{DAGGER}) and not (nx[0]=='ا' and i+2<len(L) and L[i+2][0]=='ل'
                    and c in 'وفبك' and i<=1 and (SUKUN in L[i+2][1] or (not L[i+2][1] and i+3<len(L) and SHADDA in L[i+3][1]))):
                if vowel=='a' and nx[0] in 'اى': vowel,long='ā',True; i+=1
                elif vowel=='u' and nx[0]=='و': vowel,long='ū',True; i+=1
                elif vowel=='i' and nx[0] in 'يى': vowel,long='ī',True; i+=1
            open_(c+vowel,long,wi)
            if coda:
                close(coda)
                if nx and nx[0] in 'اى' and not nx[1]: i+=1
            i+=1
    # pause at the end of the hemistich: a final short vowel is sung long (rhyme), tanween -an becomes ā
    if syl:
        last=syl[-1]
        if last[0].endswith(('an',)) and words and TF in ''.join(words[-1]): last[0]=last[0][:-1]; last[2]-=1; last[1]=True
        elif not last[1] and last[2]==0: last[1]=True
    out=[]
    for t,long,codas,w in syl:
        heavy=int(long)+codas
        out.append([t,'u' if heavy==0 else ('-' if heavy==1 else '='),w])
    return out

def main(path):
    n=0
    for raw in open(path,encoding='utf-8'):
        s=raw.strip()
        if not s: continue
        if s.startswith('['): print(s); continue
        n+=1; y=syllabify(s); words=[w for w in s.split() if letters(w)]
        print(f'L{n:02d}  syllables={len(y)}  long={sum(x[1]!="u" for x in y)}  pattern: {"".join(x[1] for x in y)}')
        print('     '+' | '.join(f'{w} {"".join(x[1] for x in y if x[2]==i)}' for i,w in enumerate(words)))
    if not re.search('[\u064b-\u0652]',open(path,encoding='utf-8').read()):
        print('WARNING: no harakat found; syllable weights are unreliable. Vocalize the text yourself first.')
if __name__=='__main__': main(sys.argv[1])
