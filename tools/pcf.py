import struct
def pcf(d,H=12,A=10):
    """{JISコード: H行の16ビット値}（A は基準線までの行数）"""
    n=struct.unpack_from('<I',d,4)[0]; T={}
    for i in range(n):
        t,f,s,o=struct.unpack_from('<4I',d,8+16*i); T[t]=o
    def e(o): return '>' if struct.unpack_from('<I',d,o)[0]&4 else '<'
    o=T[4]; E=e(o); fm=struct.unpack_from('<I',d,o)[0]; M=[]
    if fm&0x100:
        c=struct.unpack_from(E+'H',d,o+4)[0]
        for i in range(c): M.append([b-128 for b in d[o+6+5*i:o+11+5*i]])
    else:
        c=struct.unpack_from(E+'I',d,o+4)[0]
        for i in range(c): M.append(struct.unpack_from(E+'5h',d,o+8+12*i))
    o=T[8]; E=e(o); fm=struct.unpack_from('<I',d,o)[0]; c=struct.unpack_from(E+'I',d,o+4)[0]
    of=struct.unpack_from(E+'%dI'%c,d,o+8); base=o+8+4*c+16; pad=1<<(fm&3); msbyte=fm&4; msbit=fm&8; unit=1<<((fm>>4)&3)
    G=[]
    for i,(l,r,w,a,de) in enumerate(M):
        W=r-l; st=((W+7)//8+pad-1)//pad*pad; rows=[0]*H
        for y in range(a+de):
            b=d[base+of[i]+y*st:base+of[i]+(y+1)*st]
            if bool(msbyte)!=bool(msbit) and unit>1: b=b''.join(b[k:k+unit][::-1] for k in range(0,len(b),unit))
            if not msbit: b=bytes(int(format(x,'08b')[::-1],2) for x in b)
            v=int.from_bytes(b[:2].ljust(2,b'\0'),'big')>>max(l,0); Y=A-a+y
            if 0<=Y<H: rows[Y]=v&0xffff
        G.append(rows)
    o=T[32]; E=e(o); a,b,c1,c2,_=struct.unpack_from(E+'5H',d,o+4); R={}; k=o+14
    for h in range(c1,c2+1):
        for l in range(a,b+1):
            g=struct.unpack_from(E+'H',d,k)[0]; k+=2
            if g!=0xffff: R[h<<8|l]=G[g]
    return R
