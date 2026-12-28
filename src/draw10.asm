; 本体に足す部品（実行時に別の領域へ読み込む）。先頭に入口の表
cpu 386
%define MARK 0x5a
%define MARK2 0x5b
; BIG=大きい字の大きさ（12 か 10。組み立てるときに -DBIG で渡す）
%define UP ((BIG-9+1)/2)   ; 英数字を下げる量
bits 16
org 0
  dw draw, width, odraw, owidth, 0
draw:                       ; ax=x dx=y bx=面 / bp+6 間隔 bp+8 文字列 bp+C 字体 / retf 0xA
  push bp
  mov bp,sp
  push ds
  push si
  push ax
  lds si,[bp+0xc]
  call tall
  lds si,[bp+8]
.s: lodsb
  or al,al
  js .jp
  jnz .s
  lds si,[bp+8]
  cmp byte [si],' '         ; 1字だけの空白は、直前が日本語なら幅0
  jne .en
  cmp byte [si+1],0
  jne .en
  cmp byte [cs:lastjp],1
  jne .en
  pop ax
  pop si
  pop ds
  pop bp
  retf 0xa
.en:
  mov byte [cs:lastjp],0
  lds si,[bp+0xc]
  cmp byte [si+0x81],MARK2
  je .en3
  cmp byte [si+0x81],MARK
  pop ax
  pop si
  pop ds
  jne .en2
  push ds
  push si
  lds si,[bp+0xc]
  mov byte [si],6
  pop si
  pop ds
  push dword [bp+0xc]
  push dword [bp+8]
  push word [bp+6]
  push cs
  call odraw
  push ds
  push si
  lds si,[bp+0xc]
  mov byte [si],7
  pop si
  pop ds
  pop bp
  retf 0xa
.en2:
  pop bp
  jmp odraw
.en3:
  mov byte [si],9
  pop ax
  pop si
  pop ds
  call shade
  add dx,UP
  push dword [bp+0xc]
  push dword [bp+8]
  push word [bp+6]
  push cs
  call odraw
  push ds
  push si
  lds si,[bp+0xc]
  mov byte [si],BIG
  pop si
  pop ds
  pop bp
  retf 0xa
.jp:
  pop ax
  pop si
  pop ds
  sub sp,32
  pusha
  push ds
  push es
  mov [bp-2],ax
  mov [bp-4],dx
  push si
  push ds
  lds si,[bp+0xc]
  cmp byte [si+0x81],MARK2
  pop ds
  pop si
  jne .ns
  call shade
.ns:
  mov ax,[COL]
  mov [bp-8],ax
  mov ax,[COL+2]
  mov [bp-6],ax
  mov ax,[bx]
  mov [bp-10],ax
  mov ax,[bx+2]
  mov [bp-12],ax
  movzx eax,word [bx+6]
  shl eax,4
  movzx ecx,word [bx+4]
  add eax,ecx
  mov [bp-16],eax
  lds bx,[bp+0xc]
  mov al,[bx]
  mov word [bp-24],0        ; 英数字の縦のずれ
  mov byte [bp-25],8        ; 日本語の字の大きさ
  cmp byte [bx+0x81],MARK2
  jne .h0
  mov al,9
  mov word [bp-24],UP
  mov byte [bp-25],BIG
.h0:
  cmp byte [bx+0x81],MARK
  jne .h
  mov al,6
.h:
  mov [bp-18],al            ; 字体の高さ
  mov byte [bp-19],3        ; 主な色
  mov byte [bp-20],0        ; 影の色
  mov word [bp-22],0        ; 縦のずれ
  cmp al,8
  jne .a
  mov byte [bp-19],2
.a: cmp al,6
  jne .b
  mov byte [bp-19],1
  mov word [bp-22],-1
.b: cmp al,9
  jne .c
  mov byte [bp-19],1
  mov byte [bp-20],3
.c: lds si,[bp+8]
  cmp byte [si+1],0
  je .next                  ; 1字ずつのときは記憶を保つ
  mov byte [cs:lastjp],0
.next:
  lodsb
  or al,al
  jz .end
  js .two
  cmp al,' '
  jne .asc
  cmp si,[bp+8]
  je .asc
  mov di,si
  sub di,[bp+8]
  cmp di,1
  je .asc                   ; 行頭の空白は残す
  cmp byte [si],' '
  je .asc
  cmp byte [si-2],' '
  je .asc
  cmp byte [cs:lastjp],1
  je .next
  test byte [si],0x80
  jnz .next
.asc:
  mov byte [cs:lastjp],0
  push ds
  push si
  lds bx,[bp+0xc]
  movzx si,al
  dec si
  movzx cx,byte [bx+si+2]
  shl si,1
  mov si,[bx+si+0x82]
  add si,bx
  jcxz .noadv
  mov ax,[bp-2]
  add ax,cx
  cmp ax,[bp-12]
  ja .stop
  movzx dx,byte [bp-18]
  mov ax,[bp-4]
  add ax,[bp-24]
.r1:
  call rowptr
  push cx
  push ax
  mov ah,4
  lodsb
.p1:
  rol al,2
  push ax
  and ax,3
  call plot
  pop ax
  inc di
  dec cx
  jz .e1
  dec ah
  jnz .p1
  lodsb
  mov ah,4
  jmp .p1
.e1:
  pop ax
  pop cx
  inc ax
  dec dx
  jnz .r1
  add cx,[bp+6]
  add [bp-2],cx
.noadv:
  pop si
  pop ds
  jmp .next
.stop:
  pop si
  pop ds
  jmp .end
.two:
  cmp al,0x90               ; 81-8F=1バイト目 90-FE=2バイト目
  jae .tr
  mov [cs:lead],al
  jmp .next
.tr:
  mov byte [cs:lastjp],1
  mov ah,[cs:lead]
  sub ax,0x8190
  movzx cx,ah
  movzx di,al
  imul cx,cx,111
  add di,cx
  cmp byte [bp-25],BIG
  je .g12
  shl di,3
  add di,glyphs
  jmp .g8
.g12:
  imul di,di,BIG*2
  add di,glyph12
.g8:
  movzx ax,byte [bp-25]
  add ax,[bp-2]
  cmp ax,[bp-12]
  ja .end
  push si
  mov si,di
  mov ax,[bp-4]
  add ax,[bp-22]
  jns .top                  ; いちばん上の行は、上へずらすと切れるのでそのまま
  xor ax,ax
.top:
  movzx dx,byte [bp-25]
.r2:
  call rowptr
  mov ch,[cs:si]
  mov cl,0
  inc si
  cmp byte [bp-25],BIG
  jne .r3
  mov cl,[cs:si]
  inc si
.r3:
  mov [bp-28],cx
  mov byte [cs:prev],0
  mov ch,[bp-25]
.p2:
  push ax
  mov al,[bp-19]
  shl word [bp-28],1
  jc .d2
  mov al,0
  test byte [cs:prev],1
  jz .d2
  mov al,[bp-20]
.d2:
  cmp al,[bp-19]
  sete [cs:prev]
  or al,al
  jz .n2
  movzx ax,al
  call plot
.n2:
  pop ax
  inc di
  dec ch
  jnz .p2
  inc ax
  dec dx
  jnz .r2
  movzx ax,byte [bp-25]
  add [bp-2],ax
  pop si
  jmp .next
.end:
  mov ax,[bp-2]
  mov [bp-32-2],ax
  pop es
  pop ds
  popa
  mov sp,bp
  pop bp
  retf 0xa

shade:                      ; ds=ゲームのデータ。影が文字と同じ色なら黒にする
  push ax
  mov al,[COL+1]
  cmp al,[COL+3]
  jne .x
  mov byte [COL+3],0
.x: pop ax
  ret
rowptr:                     ; ax=行 → es:di
  push eax
  push ecx
  mov word [cs:vis],0
  cmp ax,[bp-10]
  jae .x
  movzx eax,ax
  movzx ecx,word [bp-12]
  imul eax,ecx
  add eax,[bp-16]
  movzx ecx,word [bp-2]
  add eax,ecx
  mov di,ax
  and di,15
  shr eax,4
  mov es,ax
  inc word [cs:vis]
.x: pop ecx
  pop eax
  ret
plot:                       ; ax=色番号
  cmp word [cs:vis],0
  je .x
  push si
  mov si,ax
  mov al,[bp+si-8]
  pop si
  cmp al,0xff
  je .x
  mov [es:di],al
.x: ret

tall:                       ; ds:si=字体
  cmp byte [si],6
  je .six
  cmp byte [si],9
  jne .x
  mov byte [si],BIG
  mov byte [si+0x81],MARK2
.x: ret
.six:
  mov byte [si],7
  mov byte [si+0x81],MARK
  ret

width:                      ; ax=間隔 / bp+6 文字列 bp+A 字体 / retf 8
  push bp
  mov bp,sp
  push ds
  push si
  push ax
  lds si,[bp+0xa]
  call tall
  lds si,[bp+6]
.s: lodsb
  or al,al
  js .jp
  jnz .s
  pop ax
  pop si
  pop ds
  pop bp
  jmp owidth
.jp:
  pop ax
  push bx
  push cx
  push dx
  push di
  push es
  mov bx,ax
  lds si,[bp+6]
  les di,[bp+0xa]
  xor dx,dx
  mov ah,0                  ; 直前が日本語か
.n: lodsb
  or al,al
  jz .end
  js .two
  cmp al,' '
  jne .asc
  cmp byte [si],' '
  je .asc
  cmp ah,1
  je .n
  test byte [si],0x80
  jz .asc
  mov cx,si
  sub cx,[bp+6]
  cmp cx,1
  je .n
  cmp byte [si-2],' '
  jne .n
.asc:
  mov ah,0
  push bx
  movzx bx,al
  movzx cx,byte [es:bx+di+1]
  pop bx
  jcxz .n
  add dx,cx
  cmp byte [si],0
  je .n
  add dx,bx
  jmp .n
.two:
  cmp al,0x90
  jb .n
  mov ah,1
  add dx,8
  cmp byte [es:di+0x81],MARK2
  jne .n
  add dx,BIG-8
  jmp .n
.end:
  mov ax,dx
  pop es
  pop di
  pop dx
  pop cx
  pop bx
  pop si
  pop ds
  pop bp
  retf 8

vis dw 0
prev db 0
lead db 0x81
lastjp db 0
odraw: incbin "odraw.bin"
owidth: incbin "owidth.bin"
align 2
glyphs: incbin "glyph.bin"

glyph12:
  incbin "glyph12.bin"
