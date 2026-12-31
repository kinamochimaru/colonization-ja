; 起動直後の選択画面の日本語版（COLJPM.COM）。1〜3 のキーを待ち、その番号を終了コードで返す
; 字形と画面は tools/launcher.py が作る（launcher.inc）
cpu 386
bits 16
org 0x100
start:
  mov ax,3
  int 0x10                  ; 80桁25行の文字画面。字形も元に戻る
  mov bp,glyphs             ; 使っていない文字の形を、日本語の字に置き換える
  mov si,ranges
.f:
  lodsw                     ; 始まりの文字
  mov dx,ax
  lodsw                     ; 文字の数。0 なら終わり
  mov cx,ax
  jcxz .d
  push cx
  mov ax,0x1100
  mov bx,0x1000             ; 1字16行
  push si
  push bp
  int 0x10
  pop bp
  pop si
  pop cx
  shl cx,4
  add bp,cx
  jmp .f
.d:
  mov ax,0xb800
  mov es,ax
  mov si,screen
.l:
  lodsw                     ; 画面の位置
  cmp ax,-1
  je .k
  mov di,ax
  lodsb
  mov ah,al                 ; 色
.c: lodsb
  or al,al
  jz .l
  stosw
  jmp .c
.k:
  mov ah,2
  mov bh,0
  mov dx,CURSOR
  int 0x10
.w:
  xor ah,ah
  int 0x16
  sub al,'0'
  cmp al,1
  jb .w
  cmp al,3
  ja .w
  push ax
  mov ax,3
  int 0x10
  pop ax
  mov ah,0x4c
  int 0x21
%include "launcher.inc"
