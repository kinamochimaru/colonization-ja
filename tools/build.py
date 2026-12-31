"""日本語版のファイルを組み立てる。

  python tools/build.py 元のMPS/COLONIZEの写し 8|10|12

out/j8、out/j10、out/j12 に作る。中には原作のデータが入るので、人に渡さないこと。
"""
import shutil,subprocess,os,re,sys,gzip
from PIL import Image,ImageDraw,ImageFont
R=os.path.dirname(os.path.dirname(os.path.abspath(__file__)))+'/'
G=os.path.join(sys.argv[1],''); SZ=int(sys.argv[2]); assert SZ in(8,10,12); BIG=SZ>8
O=R+'out/work/'; J=R+'out/j%d/'%SZ; T=R+'translation/'
os.makedirs(O,exist_ok=True); shutil.rmtree(J,ignore_errors=True); shutil.copytree(G,J,symlinks=True)
# 文字の番号は保存ファイルにも入るので、版が変わっても変えない（chars.txt に足していく）
CT=T+'chars.txt'; chars={c:i for i,c in enumerate(open(CT,encoding='utf8').read().rstrip('\n'))} if os.path.exists(CT) else {}; warn=[]
def enc(s):
    b=b''
    for c in s:
        if ord(c)<128: b+=c.encode()
        else:
            i=chars.setdefault(c,len(chars)); assert i<1665; b+=bytes([0x81+i//111,0x90+i%111])
    return b
KIN='、。，．・：；？！ー〜」』）】ぁぃぅぇぉっゃゅょァィゥェォッャュョ％'; OPEN='「『（【'
jp=lambda c:ord(c)>127
def kind(c):
    if 'ぁ'<=c<='ん': return 'h'
    if 'ァ'<=c<='ヶ' or c in 'ー・': return 'k'
    if '一'<=c<='龥' or c in '々〆': return 'j'
    return 'o'
def brk(s,fine=False):
    """折り返してよい所に空白を入れる（表示では幅0になる）。{ } は見ずに判断する"""
    s=re.sub('([！？]) (?=[^A-Za-z0-9])',r'\1　',s)
    out='';prev='';i=0;n=len(s);pend=''
    while i<n:
        c=s[i]
        if c in '{}':
            pend+=c;i+=1;continue
        if prev=='　' and out[-2:-1] in ('！','？') and (jp(c) or BIG and re.match('%[A-Z]|[A-Za-z0-9]',s[i:])): out+=' '
        if prev and jp(prev) and c!='　' and prev!='　':
            ok=False
            lead=c.isascii() and (c.isalnum() or c=='(') or re.match('%[A-Z]',s[i:])   # 英数字と差し込まれる語
            if c not in KIN and prev not in OPEN and lead and (prev in '、。！？」' or kind(prev)=='h' and prev not in 'っおご'): ok='x'
            if ok: pass
            elif c in KIN or prev in OPEN: ok=False
            elif prev=='を': ok=True
            elif prev in '、。！？」・' : ok=(prev!='・' or fine) and jp(c)
            elif not jp(c): ok=False
            elif fine: ok=True
            elif c in OPEN: ok=True
            elif kind(prev)=='h' and kind(c) in 'jk' and prev not in 'っおご': ok=True
            if ok:
                # 閉じ括弧の後、開き括弧の前に空白を置く
                k=0
                while k<len(pend) and pend[k]=='}': k+=1
                out+=pend[:k]+' '+pend[k:]; pend=''
        out+=pend; pend=''
        if c=='%':
            m=re.match(r'%[A-Za-z]+\d*[%$]{0,2}',s[i:]) or re.match('%',s[i:]); out+=m.group(); prev=m.group()[-1]; prev='0'; i+=m.end(); continue
        out+=c; prev=c; i+=1
    out+=pend
    # 長すぎる語（44バイト超）は文字の間でも切る
    r=[]
    for w in out.split(' '):
        if not fine and len(re.sub('[{}]','',w).encode('cp932','replace'))>30 and all(jp(c) or c in '{}' for c in w): w=brk(w,True)
        r.append(w)
    return ' '.join(r)
CW=8
def px(s): return sum(CW if jp(c) else 0 if c in '{}^' else 6 for c in s)
def split(l,mx=70,W=300):
    """元の行の長さに合わせて、空白で行を分ける"""
    o=[];cur=''
    for w in l.split(' '):
        t=(cur+' '+w) if cur else w
        # ^ で始まる行は次の行と続かないので、画面の幅いっぱいまで詰める
        if cur and ((px(t.replace(' ','') if jp(t[-1]) else t)>W) if (cur[0]=='^' and not o) else len(enc(t))>mx): o.append(cur); cur=w
        else: cur=t
    return o+[cur]
def load(f):
    r={};k=None
    for l in open(T+f,encoding='utf8').read().split('\n'):
        m=re.fullmatch('@([A-Z][A-Z0-9_]*)',l)
        if m: k=m.group(1); assert k not in r,k; r[k]=[]
        elif k: r[k].append(l)
    for k in r:
        while r[k] and r[k][-1]=='': r[k].pop()
    return r
def sect(d,sec):
    m=re.search(rb'(?m)^@'+sec.encode()+rb'[ \t]*\r?\n',d); assert m,sec
    e=re.search(rb'(?m)^@[A-Z;][^\r\n]*\r?$',d[m.end():]); return m.end(),(m.end()+e.start() if e else len(d))
KINGF=('VICEROY','VICEROY2','KINGLOSE','KINGWIN')   # 国王の巻物は別の字体
def body(f,tr,flow=True):
    d=open(J+f,'rb').read()
    for sec,L in tr.items():
        a,e=sect(d,sec); s=d[a:e]; hd=re.match(rb'(?:[ \t]*@[a-z]+[^\r\n]*\r?\n|[ \t]*\r?\n)*',s).group(0)
        hd=b''.join(x for x in hd.splitlines(True) if not x.startswith(b'@options') and not ((sec.startswith('TUTORIAL') or sec=='LOADGAME') and x.startswith(b'@smallfont')))
        global CW; CW=SZ if BIG and not re.search(rb'@smallfont',hd) and sec not in KINGF else 8
        # 大きい字のときは窓も広げ、行数が増えすぎないようにする
        if CW>8 and sec in ('DOS','DOSYES','RETIRE') and b'@width' not in hd: hd=b'@width=120\r\n'+hd  # 既定の幅では1行に入らない
        if CW>8: hd=re.sub(rb'@width=(\d+)',lambda m:b'@width=%d'%max(int(m.group(1)),min(300,int(m.group(1))*(5 if SZ==12 else 4.5)//4)),hd)
        w=re.search(rb'@width=(\d+)',hd); w=int(w.group(1)) if w else 190
        var=set(re.findall(rb'%[A-Z]+\d*',s)); var2=set(re.findall(rb'%[A-Z]+\d*',enc('\n'.join(L))))
        if var!=var2: warn.append((f,sec,'vars',sorted(var^var2)))
        out=[];opt=False;islist=not re.search(rb'@width|^\^|"',s)
        for l in L:
            if l in('','@options'): opt=True; out.append(l); continue
            if opt or islist or l.startswith('^^') or re.search(':$',l) and len(l)<6 or not flow:
                if (opt or islist) and flow and not islist:
                    qx=px(l)
                    if qx>w-4: warn.append((f,sec,'option',qx,w,l))
                out.append(brk(l) if islist and flow and '%' not in l else l); continue
            out+=split(brk(l,w<=130),70,w-4)
        for l in out:
            if l in L and (opt or islist): continue
            for q in l.split(' '):
                q_=re.sub(r'%STRING\d','□'*9,re.sub(r'%NUMBER\d[$%]*','00000',q))
                if px(q_)>w-8 and not l.startswith('^'): warn.append((f,sec,'語が長い',px(q_),w,q))
        n=1;cx=0                                # 高さの見積もり（画面からはみ出すとゲームが止まる）
        for l in out:
            if l=='' or l[0]=='^' or opt and l in L: n+=1;cx=0
            for q in l.split(' '):
                if cx+px(q)>w-6: n+=1;cx=0
                cx+=px(q)
        y=re.search(rb'@y=(\d+)',hd); y=int(y.group(1)) if y else 0
        if not islist and n*(CW+1 if CW>8 else 10)+y>185: warn.append((f,sec,'height',n))
        d=d[:a]+hd+enc('\r\n'.join(out))+b'\r\n\r\n'+d[e:]
        if f=='PEDIA.TXT' and BIG: warn.append(('P',sec,n))
        no=len(enc('\n'.join(out))); n0=len(re.sub(rb'(?m)^;.*\n','',s[len(hd):])) if False else len(s)-len(hd)
        if flow and no>n0*1.1 and no>200: warn.append((f,sec,'size',no,n0))
    open(J+f,'wb').write(d)
g=load('game1.txt'); g2=load('game2.txt'); assert not set(g)&set(g2),set(g)&set(g2); g.update(g2); g.update(load('big.txt') if SZ==12 else {}); body('GAME.TXT',g)
have=set(re.findall(rb'(?m)^@([A-Z][A-Z0-9_]*)[ \t]*\r?$',open(G+'GAME.TXT','rb').read())); print('GAME 未訳',[x.decode() for x in have if x.decode() not in g])
p=load('pedia.txt')
if BIG: p.update({k:v for k,v in load('bigpedia.txt').items() if SZ==12 or k in ('BUILDING12','BUILDING13','JOB10','JOB16')})
for i in range(16,24): p['TERRAIN%d'%i]=p['TERRAIN%d'%(i-8)]
have=set(re.findall(rb'(?m)^@([A-Z][A-Z0-9_]*)[ \t]*\r?$',open(G+'PEDIA.TXT','rb').read())); print('PEDIA 未訳',[x.decode() for x in have if x.decode() not in p])
body('PEDIA.TXT',p)
me=load('mapedit.txt'); body('MAPEDIT.TXT',me)
def lines(f,tr):
    d=open(J+f,'rb').read()
    for sec,L in tr.items():
        a,e=sect(d,sec); src=[x for x in d[a:e].split(b'\r\n')]; src=[x for x in src if not x.startswith(b';')]
        while src and not src[-1].strip(): src.pop()
        if f=='WOODCUT.TXT': L=L+[x.decode() for x in src[len(L):]]
        assert len(src)==len(L),(f,sec,len(src),len(L)); d=d[:a]+enc('\r\n'.join(L))+b'\r\n\r\n'+d[e:]
    open(J+f,'wb').write(d)
for f in('LABELS','MENU','WOODCUT','MAPMENU'): lines(f+'.TXT',load(f.lower()+'.txt'))
# 用語
N={}
for l in open(T+'names.txt',encoding='utf8'):
    if l.strip(): k,v=l.rstrip('\n').split('=',1); N[k]=v.split('|')
o=[];sec='';used=set()
for l in open(J+'NAMES.TXT','rb').read().decode('latin1').split('\r\n'):
    if l.startswith('@'): sec=l[1:].strip()
    elif l and l[0]!=';' and sec not in('COLORS','SCENARIO','NATIONABBREV_'):
        f=l.split(';')[0].split(','); k=f[0].strip()
        if k in N:
            used.add(k); v=N[k]
            for i,x in enumerate(v): f[i]=x
            l=','.join(f)
        elif sec not in('NATIONABBREV',): warn.append(('NAMES',sec,l))
    o.append(l)
open(J+'NAMES.TXT','wb').write(b'\r\n'.join(enc(x) if any(jp(c) for c in x) else x.encode('latin1') for x in o))
if set(N)-used: warn.append(('NAMES 未使用',set(N)-used))
# 植民地の名前
C=load('colony.txt'); d=open(J+'COLONY.TXT','rb').read()
for sec,L in C.items():
    L=' '.join(L).split(); a,e=sect(d,sec); src=[x for x in d[a:e].split(b'\r\n') if x.strip()]
    assert len(L)==len(src),(sec,len(L),len(src)); r=[]
    for x,y in zip(src,L):
        assert len(y)<=11,y; r.append(enc(y)+x[x.find(b','):] if b',' in x else enc(y))
    d=d[:a]+b'\r\n'.join(r)+b'\r\n'+d[e:]
open(J+'COLONY.TXT','wb').write(d)
EMPTY=enc('(空き)')+b' '
exec(open(T+'strings.py',encoding='utf8').read())   # 本体にある文（位置, 原文, 訳文）。公開していない
for f in('OPENING.TXT',):
    d=open(J+f,'rb').read(); assert d.count(LOADSTR)==1; open(J+f,'wb').write(d.replace(LOADSTR,enc('読み込んでいます・・・')))
fn=ImageFont.truetype(R+'fonts/misaki_gothic_2nd.ttf',8); g=b''
for c in chars:
    im=Image.new('1',(8,8)); ImageDraw.Draw(im).text((0,0),c,font=fn,fill=1); r=im.tobytes(); assert any(r) or c=='　',c; g+=r
open(O+'glyph.bin','wb').write(g)
from pcf import pcf
PF=pcf(gzip.open(R+'fonts/'+('shnmk12' if SZ==12 else 'mplus_j10r')+'.pcf.gz','rb').read()); g=b''
for c in chars:
    e=c.encode('euc_jp'); D=PF[(e[0]&127)<<8|e[1]&127]; D=D if SZ==12 else D[2:12] if D[11] and not D[1] else D[1:11]; assert any(D) or c=='　',c; g+=b''.join(v.to_bytes(2,'big') for v in D)
assert len(g)==2*(12 if SZ==12 else 10)*len(chars); open(O+'glyph12.bin','wb').write(g)
exec(open(R+'tools/patch.py',encoding='utf8').read())
patch('OPENING.EXE'); patch('MAPEDIT.EXE'); strs('MAPEDIT.EXE',MAPSTR); patch('VICEROY.EXE'); tweak('VICEROY.EXE'); strs('VICEROY.EXE',VICSTR)
open(CT,'w',encoding='utf8').write(''.join(chars)+'\n'); print('chars',len(chars))
for w in warn: print(*w)
for f in('GAME','PEDIA','NAMES','LABELS','MENU','COLONY'): print(f,os.path.getsize(G+f+'.TXT'),os.path.getsize(J+f+'.TXT'),end=' ')
