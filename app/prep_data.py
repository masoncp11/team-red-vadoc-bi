"""Build the embedded data for the final scorecard page from both eVA sample files."""
import pandas as pd, json, re, sys, os
HERE=os.path.dirname(os.path.abspath(__file__))
ROOT=os.path.dirname(HERE)
fs=sys.argv[1:3] if len(sys.argv)>2 else [os.path.join(ROOT,'data','raw','PrisonSampled2024.csv'),os.path.join(ROOT,'data','raw','PrisonSampled2025.csv')]
norm=lambda c: re.sub(r'[^a-z0-9]','',c.lower())
blank=lambda s: s.fillna('').astype(str).str.strip().str.lower().isin(['','na','nan','null','none'])
st=[]; vend={}; nig={}; cols={k:[] for k in 'olasdvrwbn'}; det={}; files=[]
for fi,f in enumerate(fs):
    d=pd.read_csv(f,dtype=str,low_memory=False); d.columns=[norm(c) for c in d.columns]
    off=len(cols['o']); files.append({'name':os.path.basename(f),'n':len(d)})
    cols['o']+=d['order'].fillna('').tolist(); cols['d']+=d['ordereddate'].fillna('').tolist()
    cols['l']+=d['orderlinenumber'].fillna('0').astype(float).astype(int).tolist()
    cols['a']+=[round(float(x),2) for x in d['linetotal']]
    for s in d['orderstatus'].fillna(''):
        if s not in st: st.append(s)
        cols['s'].append(st.index(s))
    for v in d['vendorname'].fillna(''):
        if v not in vend: vend[v]=len(vend)
        cols['v'].append(vend[v])
    for v in d['nigpdescription'].fillna('Unknown'):
        if v not in nig: nig[v]=len(nig)
        cols['n'].append(nig[v])
    cols['r']+=(~blank(d['requisitionsubmitteddate'])).astype(int).tolist()
    sw=['swamminority','swamwoman','swamsmall','swammicrobusiness']
    known=~pd.concat([blank(d[c]) for c in sw],axis=1).all(axis=1)
    cols['w']+=known.astype(int).tolist()
    bits=sum(((~blank(d[c])) & (pd.to_numeric(d[c],errors='coerce').fillna(0)>=1)).astype(int)*(1<<i) for i,c in enumerate(sw))
    cols['b']+=bits.tolist()
    d['base']=d['order'].str.replace(r'-V\d+$','',regex=True)
    fam=set(d.loc[d['linetotal'].astype(float)>=1e6,'base'])
    for i,r in d[d.base.isin(fam)].iterrows():
        det[off+i]={'desc':r['itemdescription'],'q':float(r['quantityordered']),'up':float(r['unitprice'])}
data={'files':files,'status':st,'vendors':list(vend),'nigp':list(nig),'cols':cols,'detail':det}
s=json.dumps(data,separators=(',',':'),ensure_ascii=False).replace('</','<\\/')
open(os.path.join(HERE,'data.json'),'w').write(s); print(round(len(s)/1e6,2),'MB',len(det),'detail rows',st)
