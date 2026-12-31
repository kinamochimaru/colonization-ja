"""起動直後の選択画面の日本語版 COLJPM.COM を作る。 python tools/launcher.py 出力.com"""
import os,sys,gzip,subprocess,tempfile
R=os.path.dirname(os.path.dirname(os.path.abspath(__file__)))+'/'
sys.path.insert(0,R+'tools')
from pcf import pcf
P=pcf(gzip.open(R+'fonts/shnmk16.pcf.gz','rb').read(),16,14)
BOX=dict(zip('═║╔╗╚╝',b'\xcd\xba\xc9\xbb\xc8\xbc')); W=44
free=[c for c in range(0x80,0x100) if c not in BOX.values()]; code={}
def enc(s):
    o=[]
    for c in s:
        if c in BOX: o.append(BOX[c])
        elif ord(c)<128: o.append(ord(c))
        else:
            if c not in code: code[c]=(free.pop(0),free.pop(0))
            o+=code[c]
    return bytes(o)
w=lambda s:sum(1 if ord(c)<128 or c in BOX else 2 for c in s)
row=lambda s:'║ '+s+' '*(W-w(s))+' ║'
bar=row('-'*W)
L=['╔'+'═'*(W+2)+'╗',bar,row(" Sid Meier's Colonization  起動メニュー"),bar,row(' 1) ゲームを始める'),row(' 2) 地図エディタを開く'),bar,row(' 3) 終了する'),bar,'╚'+'═'*(W+2)+'╝']
ASK='番号のキーを押してください [1-3]: '
db=lambda b:'db '+','.join(map(str,b))+'\n'
t='screen:\n'
for y,s in enumerate(L): t+='dw %d\n'%(y*160)+db(b'\x2e'+enc(s)+b'\0')
t+='dw %d\n'%(len(L)*160)+db(b'\x07'+enc(ASK)+b'\0')+'dw -1\n'
t+='CURSOR equ %d\n'%(len(L)<<8|w(ASK))
g={}
for c,(a,b) in code.items():
    e=c.encode('euc_jp'); D=P[(e[0]&127)<<8|e[1]&127]; assert any(D),c
    g[a]=bytes(v>>8 for v in D); g[b]=bytes(v&255 for v in D)
r=[]
for c in sorted(g):
    if r and r[-1][0]+r[-1][1]==c: r[-1][1]+=1
    else: r.append([c,1])
t+='ranges:\n'+''.join('dw %d,%d\n'%tuple(x) for x in r)+'dw 0,0\nglyphs:\n'+''.join(db(g[c]) for c in sorted(g))
with tempfile.TemporaryDirectory() as d:
    open(d+'/launcher.inc','w').write(t)
    subprocess.run(['nasm','-f','bin','-i',d+'/','-o',os.path.abspath(sys.argv[1]),R+'src/launcher.asm'],check=True)
print(sys.argv[1],os.path.getsize(sys.argv[1]),'字',len(code))
