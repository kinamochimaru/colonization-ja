import struct,hashlib
def patch(name):
    x=bytearray(open(G+name,'rb').read()); h=list(struct.unpack_from('<14H',x,0)); H=h[4]*16
    dr=x.find(bytes.fromhex('c8660000525053575633c0'.replace('33c0','2bc0')),H)
    if dr<0: dr=x.find(bytes.fromhex('c866000052505357562bc0'),H)
    wi=x.find(bytes.fromhex('c80200005057561ec576'),H)
    if wi<0: wi=x.find(bytes.fromhex('c8020000505756c57606'),H)
    assert dr>0 and wi>0,(name,dr,wi)
    dl,wl=dr-H,wi-H; DL,WL=0xc28a-0xc11c,0xc2ee-0xc2a6
    # 関数の区画（番地）は呼び出しの記録から求める: 再配置表で調べた far call
    rel=[struct.unpack_from('<HH',x,h[12]+4*i) for i in range(h[3])]
    seg=None
    for o,s in rel:
        a=H+s*16+o
        if x[a-3]==0x9a:
            fo,fs=struct.unpack_from('<HH',x,a-2)
            if fs*16+fo==dl: seg=fs;off=fo
    assert seg is not None
    inside=[(o,s) for o,s in rel if dl<=s*16+o<dl+DL]; win=[(o,s) for o,s in rel if wl<=s*16+o<wl+WL]
    assert len(inside)==2 and len(win)==1,(inside,win)
    od=bytes(x[dr:dr+DL]); ow=bytes(x[wi:wi+WL]); open(O+'odraw.bin','wb').write(od); open(O+'owidth.bin','wb').write(ow)
    b=O+'blob.bin'
    c1=[od.find(b'\xa1')]  # 色の置き場所
    subprocess.run(['nasm','-f','bin','-i',O]+['-DBIG=%d'%SZ,'-DCOL=%d'%struct.unpack_from('<H',od,c1[0]+1)[0],'-o',b,R+('src/draw10.asm' if BIG else 'src/draw8.asm')],check=True)
    B=open(b,'rb').read(); _,_,oo,wo=struct.unpack_from('<4H',B,0)
    fx=[oo+s*16+o-dl for o,s in inside]+[wo+s*16+o-wl for o,s in win]
    while len(x)%16: x.append(0)
    fp=len(x); so=off+8
    subprocess.run(['nasm','-f','bin','-o',O+'stub.bin',R+'src/stub.asm']+['-D%s=%d'%kv for kv in dict(ORG=so,PARAS=(len(B)+15)//16,FPOS=fp,BLEN=len(B),CSEG=seg,FIX1=fx[0],FIX2=fx[1],FIX3=fx[2],DRAWO=off,WIDO=off+wl-dl,ECS=h[11],EIP=h[10]).items()],check=True)
    S=open(O+'stub.bin','rb').read(); assert len(S)<=DL-8,len(S)
    x[dr+8:dr+8+len(S)]=S
    keep=[r for r in rel if r not in inside]
    for i,(o,s) in enumerate(keep): struct.pack_into('<HH',x,h[12]+4*i,o,s)
    struct.pack_into('<H',x,6,len(keep)); struct.pack_into('<HH',x,20,so,seg)
    open(J+name,'wb').write(bytes(x)+B); print(name,'stub',len(S),'blob',len(B),'seg %x:%x'%(seg,off))
h12=lambda b:hashlib.sha1(b).hexdigest()[:12]
# 行の間隔が決め打ちの所を直す（位置, 元の値の SHA1 の先頭, 新しい値）
CODE=[
 (0x38bc1,'9af8b3e49901','6bdb09'),(0x38e33,'cda9bce4fa9f','8346a609'),(0x38acc,'5239a9fea7dc','bbb100'), # 経済の報告: 行の間隔 8 → 9
 (0x38874,'9af8b3e49901','6bdb09'),(0x389c2,'16c932cf0fad','8346a809'),(0x38888,'48a020823fef','837efa10'),(0x389c9,'9032a39ba9bc','837e9c0f'), # 倉庫の報告: 17行 → 15行、間隔 9
 (0x6915d,'f2ea74272ed6','b91500'),               # 事典の一覧: 1列24行 → 21行
 (0x69190,'2fde5ee49796','c1e00390909090909090'), # 行の高さ 7 → 8
 (0x691ef,'d627185b247e','6a08'),
 (0x6b05e,'ad81f46bd26d','6b06aca515'),(0x6b0b2,'369952312669','6bc915'),(0x6b184,'cb980bd0d88f','833eaaa53f'),
 (0x440aa,'f5e9c6f94546','050000'),(0x442ac,'f5e9c6f94546','050000'),(0x442c4,'e72a19a20189','050900'), # 右の欄の部隊の2行
 (0x3a307,'7058027bbbf9','83468a60817e8a2c01'), # 得点の画面: 建国の父の名前を4列から3列に（10字の名前が重なるため）
 (0x72cfd,'cba6486a9010','5250668f86eafe8ec209c20f844f029326804f0a0126ff474683a6e4fe00e9b001'), # 保存と読み込みの一覧: 選択肢のすき間を1増やし、行の間隔を 7 → 8
 (0x6cd66,'6530dec75ac0','558bec26837f020cc45e04268a07b4007e092680bf81005a750148c9c39090909090909090'), # 会話の行の高さ: 選択肢が12を超える一覧だけ詰める
]
def tweak(name):
    x=bytearray(open(J+name,'rb').read())
    for a,o,n in CODE:
        n=bytes.fromhex(n); assert h12(x[a:a+len(n)])==o,hex(a); x[a:a+len(n)]=n
    a=x.find(b'(EMPTY)\0'); assert a>0 and len(EMPTY)==7; x[a:a+7]=EMPTY
    open(J+name,'wb').write(x)
def strs(name,L):
    x=bytearray(open(J+name,'rb').read())
    for a,o,n in L:
        assert x[a:a+len(o)+1]==o+b'\0' and len(n)<=len(o),(hex(a),o); x[a:a+len(o)]=n+b'\0'*(len(o)-len(n))
    open(J+name,'wb').write(x)

if BIG:  # 大きい字の版: 選択肢が10を超える窓は、元の行の高さ(9)に戻して画面からはみ出さないようにする
    new='558bec'+'26837f020a'+'c45e04'+'268a07'+'b400'+'7e0b'+'3c%02x7502b009'%SZ+'3c07750148'+'c9c3'
    CODE=[(a,o,new+'90'*((len(n)-len(new))//2)) if a==0x6cd66 else (a,o,n) for a,o,n in CODE]
    # 事典の各ページ: 見出しの2行と下の解説文は会話の字体、ステータスは小さい字体。
    # 背景を描くときに [0x89e]（小さい字体）と [0x268a]（会話の字体）を入れ替え、2行目を描いたら戻す
    def asm(org,src,size):
        open(O+'p.asm','w').write('bits 16\ncpu 386\norg %d\n'%org+src); subprocess.run(['nasm','-O9','-f','bin','-o',O+'p.bin',O+'p.asm'],check=True)
        b=open(O+'p.bin','rb').read(); assert len(b)<=size,(hex(org),len(b),size); return b+b'\x90'*(size-len(b))
    B0=0x69000; SW=0x692d9-B0
    def rep(a,e,src): CODE.append((a,h12(open(G+'VICEROY.EXE','rb').read()[a:e]),asm(a-B0,src,e-a).hex()))
    rep(0x692d7,0x692e5,'jmp short $+14\nmov eax,[0x89e]\nxchg eax,[0x268a]\njmp %d\n'%(0x692f8-B0))
    rep(0x692f3,0x69301,'jmp short %d\ntimes 5-($-$$) nop\nmov [0x89e],eax\nret\n'%(0x69301-B0))
    rep(0x6933c,0x69365,'call %d\npush dword [0x2dac]\npush dword [0x2da8]\npush dword [0x83a2]\npush dword [0x839e]\npush word 0xc8\nmov bx,0x140\nsub ax,ax\ncwd\n'%SW)
    # 2行目のあとの送り。荷・ユニット・建物は下に余白があるので詰め、解説文の場所を空ける
    for a,h in ((0x69553,4),(0x697a5,4),(0x69e6c,12),(0x6a7a5,12),(0x6ab2f,4),(0x6aeb0,12),(0x6afbe,12)):
        CODE.append((a,'43e6ba35b0d4',asm(a-B0,'call %d\nmov ax,%d\n'%(SW,min(h,SZ)),9).hex()))
    rep(0x6b39d,0x6b3ed,"""push cs
call %d
or ax,ax
jnz near %d
cmp word [bp+6],7
jne .a
mov [bp-0xc],ax
jmp short .c
.b: inc word [bp-0xc]
.c: cmp word [bp-0xc],7
jge .d
push word [bp-0xc]
push cs
call %d
add sp,2
jmp short .b
.a: push word [bp+6]
push cs
call %d
add sp,2
.d: cmp word [0xa5aa],0
je near %d
times %d-($-$$) nop
call %d
sub ax,ax
mov [bp-4],ax
mov [bp-0xa],ax
mov [0xa5ac],ax
push cs
call %d
"""%(0x6b6ba-B0,0x6b658-B0,0x6b6a6-B0,0x6b6a6-B0,0x6b658-B0,0x6b3db-0x6b39d,SW,0x6b697-B0))   # 一覧の画面は小さい字体のまま（2回入れ替えて元どおり）
    for a in (0x6b636,0x6b63f): rep(a,a+3,'jmp near %d'%(0x6b3db-B0))   # 説明から一覧へ戻る先
