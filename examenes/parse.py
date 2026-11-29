import re,json,glob,html,unicodedata,sys,os
def load(src):
    qs=[]
    for f in sorted(glob.glob(os.path.join(src,'q*.txt'))):
        for blk in re.split(r'\n(?=@)', open(f).read().strip()):
            L=[l for l in blk.strip().split('\n') if l.strip()]
            cat,lvl,ref,kw=L[0][1:].split('|')
            d={'cat':cat,'lvl':lvl,'ref':ref,'kw':kw,'src':os.path.basename(f)}
            cur=None
            for l in L[1:]:
                if l.startswith('Q: '): cur='es'; d['es']={'q':l[3:],'o':[],'x':''}
                elif l.startswith('q: '): cur='en'; d['en']={'q':l[3:],'o':[],'x':''}
                elif l.startswith('= '): d[cur]['o'].insert(0,l[2:]); d[cur]['_c']=True
                elif l.startswith('- '): d[cur]['o'].append(l[2:])
                elif l.startswith(('X: ','x: ')): d[cur]['x']=l[3:]
                else: raise SystemExit('bad line: '+l)
            qs.append(d)
    return qs
if __name__=='__main__':
    qs=load(sys.argv[1]); site=sys.argv[2]
    def norm(s): return ''.join(c for c in unicodedata.normalize('NFD',s.lower()) if unicodedata.category(c)!='Mn')
    def txt(p):
        s=open(os.path.join(site,p,'index.html')).read(); s=s[s.find('<main'):s.find('</main>')]
        return norm(html.unescape(re.sub(r'<[^>]+>',' ',s)))
    from collections import Counter
    print(len(qs), Counter(q['cat'] for q in qs), Counter(q['lvl'] for q in qs))
    seen=set()
    for i,q in enumerate(qs):
        for l in ('es','en'):
            assert len(q[l]['o'])==4, (i,q[l]['q'])
            assert len(set(q[l]['o']))==4, (i,q[l]['q'])
        if not os.path.exists(os.path.join(site,q['ref'],'index.html')): print('NOREF',q['ref']); continue
        if norm(q['kw']) not in txt(q['ref']): print('KW?',q['ref'],'|',q['kw'],'|',q['es']['q'][:70])
        if q['es']['q'] in seen: print('DUP',q['es']['q'])
        seen.add(q['es']['q'])
