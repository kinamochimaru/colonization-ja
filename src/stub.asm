; 本体の入口。末尾の部品を読み込み、描画と幅の関数をそこへつなぐ（元の描画関数の跡に置く）
cpu 386
bits 16
org ORG                     ; 関数のある区画の中での位置
start:
  pusha
  push ds
  push es
  mov bp,es                 ; PSP
  mov ax,0x5802
  int 0x21
  xor ah,ah
  push ax                   ; UMB のつなぎ
  mov ax,0x5800
  int 0x21
  push ax                   ; 割り当て方
  mov ax,0x5803
  mov bx,1
  int 0x21
  mov ax,0x5801
  mov bx,0x41               ; 上位メモリだけ
  int 0x21
  mov ah,0x48
  mov bx,PARAS
  int 0x21
  mov si,ax
  sbb di,di                 ; 失敗なら -1
  mov ax,0x5801
  pop bx
  int 0x21
  mov ax,0x5803
  pop bx
  int 0x21
  or di,di
  jz .got
  mov es,bp                 ; 上位メモリがなければ、自分の領域の端を切り出す
  mov bx,[es:2]
  mov ax,bp
  sub bx,ax
  sub bx,PARAS+1
  mov ah,0x4a
  int 0x21
  jc .bad
  mov ah,0x48
  mov bx,PARAS
  int 0x21
  jc .bad
  mov si,ax
  dec ax
  mov [es:2],ax
.got:
  mov es,bp
  mov ds,[es:0x2c]
  xor di,di
.f: cmp word [di],0
  je .g
  inc di
  jmp .f
.g: lea dx,[di+4]
  mov ax,0x3d00
  int 0x21
  jc .bad
  mov bx,ax
  mov ax,0x4200
  mov cx,FPOS>>16
  mov dx,FPOS&0xffff
  int 0x21
  mov ds,si
  mov ah,0x3f
  mov cx,BLEN
  xor dx,dx
  int 0x21
  jc .bad
  cmp ax,cx
  jne .bad
  mov ah,0x3e
  int 0x21
  mov ax,cs                 ; 読み込んだ位置に合わせる
  sub ax,CSEG
  mov bx,FIX1
  add [bx],ax
  mov bx,FIX2
  add [bx],ax
  mov bx,FIX3
  add [bx],ax
  mov di,DRAWO
  mov bx,[0]
  call .hook
  mov di,WIDO
  mov bx,[2]
  call .hook
  mov ax,cs
  add ax,ECS-CSEG
  mov [cs:.jp+3],ax
  pop es
  pop ds
  popa
.jp: jmp 0:EIP
.hook:
  mov byte [cs:di],0xea
  mov [cs:di+1],bx
  mov [cs:di+3],si
  ret
.bad:
  mov ax,0x4cff
  int 0x21
