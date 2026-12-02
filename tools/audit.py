"""Upstream coverage audit: every symbol MultiPaper referenced from a hooked upstream file must still be referenced from
the same class in the 1.21.11 tree. Writes porting/audit.txt with the hooks whose symbols are missing."""
import re,glob,os,collections
add=collections.defaultdict(collections.Counter); src=collections.defaultdict(dict)
for p in sorted(glob.glob('legacy/patches-1.20.1/server/*.patch'))+sorted(glob.glob('legacy/patches-1.20.1/api/*.patch')):
    f=None
    for l in open(p,encoding='utf-8',errors='replace'):
        l=l.rstrip('\r\n')
        if l.startswith('+++ '): f=l[6:] if l.startswith('+++ b/') else None
        elif f is None or 'puregero' in f or not f.endswith('.java'): continue
        elif l.startswith('+') and not l.startswith('+++'):
            c=l[1:].strip()
            if c and not c.startswith('import'): add[f][c]+=1; src[f][c]=os.path.basename(p)[:4]
        elif l.startswith('-') and not l.startswith('---'):
            c=l[1:].strip()
            if add[f][c]>0: add[f][c]-=1
roots=['multipaper-server/src/minecraft/java','paper-server/src/main/java','paper-api/src/main/java','purpur-server/src/main/java','purpur-api/src/main/java','multipaper-api/src/main/java']
idx={}
for r in roots:
    for d,_,fs in os.walk(r):
        for n in fs:
            if n.endswith('.java'): idx.setdefault(n,[]).append(os.path.join(d,n))
owned={os.path.basename(x)[:-5] for x in glob.glob('multipaper-server/src/main/java/puregero/**/*.java',recursive=True)}
out=[]; tot=0; miss=0
hooked=set()
for f,c in sorted(add.items()):
    base=os.path.basename(f); text=''.join(open(x,encoding='utf-8',errors='replace').read() for x in idx.get(base,[]))
    for line,n in c.items():
        if n<=0: continue
        code=re.sub(r'//.*','',line)
        toks=set(re.findall(r'\b(?:MultiPaper\w*|External\w+|\w+Packet|\w+Message)\.(?:\w+)|\bnew (\w+Packet)\b|instanceof (\w+)',code)) if False else set()
        for m in re.finditer(r'\b(\w+)\.(\w+)\(',code):
            if m.group(1) in owned: toks.add(m.group(1)+'.'+m.group(2))
        for m in re.finditer(r'\bnew (\w+)\(',code):
            if m.group(1) in owned: toks.add('new '+m.group(1))
        for m in re.finditer(r'(?:instanceof|\()\s*(ExternalPlayer)\b',code): toks.add('ExternalPlayer')
        m=re.search(r'get\(\)\.(\w+)\.(\w+)',code)
        if 'MultiPaperConfiguration' in code and m: toks.add('.'+m.group(2))
        m=re.match(r'(?:public|private|protected)\s+(?:static |final |volatile )*[\w.<>\[\]?, ]+?\s(\w+)\s*(?:\(|=|;)',code)
        if m: toks.add('decl '+m.group(1))
        for t in sorted(toks):
            tot+=1; name=t.split()[-1]
            pat=re.escape(name) if not t.startswith('new ') else r'new (?:[\w.]+\.)?'+re.escape(name)
            if not re.search((r'\b' if name[0]!='.' else '')+pat+r'\b',text):
                miss+=1; out.append(f'{src[f][line]} {base}: {t}   <<  {line[:170]}')
open('porting/audit.txt','w',encoding='utf-8').write('\n'.join(sorted(set(out))))
print(tot,'symbols checked,',len(set(out)),'missing')
