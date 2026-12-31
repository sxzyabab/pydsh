'带一条继承控制管的 Windows CRT 启动描述符'
from __future__ import annotations
lazy from .异常 import Win32错误

__all__=('继承控制标准流',)

句柄字节=8#64 位句柄
无效句柄=0xffffffffffffffff#空槽保持关闭
文件打开标志=0x01#FOPEN
是管道=0x08#FPIPE
是设备=0x40#FDEV
字符文件=2#FILE_TYPE_CHAR
管道文件=3#FILE_TYPE_PIPE

def 继承控制标准流(接口表:dict,标准输入:object,标准输出:object,标准错误:object,控制描述符:int,控制句柄:object)->bytes:
    '在子运行时分配描述符之前编码。返回的缓冲须活到 CreateProcess 返回'
    计数=控制描述符+1
    句柄偏移=4+计数
    字节=bytearray(句柄偏移+计数*句柄字节)
    字节[0:4]=int(计数).to_bytes(4,'little')
    下标=0
    while 下标<计数:
        起点=句柄偏移+下标*句柄字节
        字节[起点:起点+句柄字节]=int(无效句柄).to_bytes(句柄字节,'little')
        下标+=1
    取类型=接口表['getFileType']
    for 描述符,句柄 in ((0,标准输入),(1,标准输出),(2,标准错误),(控制描述符,控制句柄)):
        种类=取类型(句柄)
        if 描述符==控制描述符 and 种类!=管道文件:
            raise Win32错误('GetFileType',0,'控制描述符不是 Windows 管道')
        打开标志=文件打开标志
        if 种类==管道文件:
            打开标志=打开标志|是管道
        elif 种类==字符文件:
            打开标志=打开标志|是设备
        字节[4+描述符]=打开标志
        起点=句柄偏移+描述符*句柄字节
        字节[起点:起点+句柄字节]=int(句柄).to_bytes(句柄字节,'little')
    return bytes(字节)
