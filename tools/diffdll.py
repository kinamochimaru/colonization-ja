"""差分を入れた winmm.dll を作る。

  python tools/diffdll.py 元のMPS/COLONIZEの写し out/j10 出力.dll 版 "10ドット版"
"""
import sys,os,re,struct,hashlib,subprocess,tempfile
SRC,NEW,OUT,VER,LABEL=sys.argv[1:6]; H=os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))),'dll'); CC='i686-w64-mingw32-'
u=lambda *a:struct.pack('<%dI'%len(a),*a); sha=lambda b:hashlib.sha1(b).digest()
def delta(old,new,K=16):
    where={old[p:p+K]:p for p in range(len(old)-K,-1,-1)}; ops=[];i=0;lit=bytearray()
    def flush():
        if lit: ops.append(('L',bytes(lit))); lit.clear()
    last=None
    while i<len(new):
        p=None
        if last is not None and new[i:i+8]==old[last+i:last+i+8] and last+i>=0 and i+8<=len(new): p=last+i
        if p is None: p=where.get(new[i:i+K]) if i+K<=len(new) else None
        if p is None: lit.append(new[i]);i+=1;continue
        L=8; step=4096
        while step:
            while i+L+step<=len(new) and p+L+step<=len(old) and new[i+L:i+L+step]==old[p+L:p+L+step]: L+=step
            step//=2
        flush(); ops.append(('C',p,L)); last=p-i; i+=L
    flush(); return ops
files=[];data=bytearray()
for f in sorted(os.listdir(NEW)):
    if f.endswith('.SAV') or not os.path.exists(SRC+'/'+f): continue
    old=open(SRC+'/'+f,'rb').read();new=open(NEW+'/'+f,'rb').read()
    if old==new: continue
    ops=delta(old,new); q=b''; r=b''
    for o in ops:
        if o[0]=='C': q+=u(o[1],o[2]); r+=old[o[1]:o[1]+o[2]]
        else:
            q+=u(len(data)|1<<31,len(o[1])); data+=o[1]; r+=o[1]
            run=b''
            for c in o[1]+b'\0':
                if 32<=c<127: run+=bytes([c]);continue
                if len(re.findall(rb'[A-Za-z]',run.replace(b'NUMBER',b'').replace(b'STRING',b'')))>=12 and run in old: print('原文が残る',f,run)
                run=b''
    assert r==new
    body=f.encode().ljust(64,b'\0')+sha(old)+sha(new)+u(len(new),len(ops))+q; files.append(u(len(body)+4)+body)
    print(f,len(ops),sum(len(o[1]) for o in ops if o[0]=='L'))
head=b''.join(files);at=20+len(head);pat=b'CLJP'+u(len(files),0,at,at+len(data))+head+bytes(data)
names=open(H+'/exports.txt').read().split(); v=(VER.split('.')+['0']*4)[:4]; OUT=os.path.abspath(OUT)
with tempfile.TemporaryDirectory() as t:
    P=lambda n:os.path.join(t,n); open(P('patch.bin'),'wb').write(pat)
    s=['.text']
    for i,n in enumerate(names): s+=['.globl _p_%s'%n,'_p_%s: jmp *(_pf_table+%d)'%(n,4*i)]
    s+=['.section .rdata','.globl _pf_names','.align 4','_pf_names:']+['.long n%d'%i for i in range(len(names))]+['.long 0']
    s+=['n%d: .asciz "%s"'%(i,n) for i,n in enumerate(names)]+['.bss','.globl _pf_table','.align 4','_pf_table: .space %d'%(4*len(names))]
    open(P('proxy.s'),'w').write('\n'.join(s)+'\n')
    open(P('winmm.def'),'w').write('LIBRARY winmm.dll\nEXPORTS\n'+''.join('  %s=p_%s\n'%(n,n) for n in names)+'  ord2=p_PlaySoundA @2 NONAME\n')
    open(P('b.rc'),'w').write(open(H+'/coljp.rc').read().replace('{V4}',','.join(v)).replace('{VER}',VER))
    run=lambda *a:subprocess.run(a,check=True,cwd=t)
    run(sys.executable,os.path.join(os.path.dirname(H),'tools','launcher.py'),P('launcher.com'))
    run(CC+'windres','-c','65001','b.rc','-O','coff','-o','res.o')
    run(CC+'gcc','-O2','-Wall','-Wextra','-std=gnu11','-finput-charset=UTF-8','-DCOLJP_VERSION=L"%s（%s）"'%(VER,LABEL),'-c',H+'/coljp.c','-o','b.o')
    run(CC+'gcc','-c','proxy.s','-o','proxy.o')
    run(CC+'gcc','-shared','-s','-static-libgcc','-Wl,--no-insert-timestamp,--image-base,0x6E680000,--dynamicbase,--nxcompat,--enable-stdcall-fixup','-o',OUT,'b.o','proxy.o','res.o','winmm.def')
print(OUT,os.path.getsize(OUT),hashlib.sha256(open(OUT,'rb').read()).hexdigest())
