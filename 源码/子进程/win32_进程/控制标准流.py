'带一条继承控制管的 Windows CRT 启动描述符'
import struct
from .异常 import Win32错误

__all__=('继承控制标准流',)

句柄字节=8#64 位句柄
无效句柄=0xffffffffffffffff#空槽保持关闭
文件打开标志=0x01#FOPEN
是管道=0x08#FPIPE
是设备=0x40#FDEV
字符文件=2#FILE_TYPE_CHAR
管道文件=3#FILE_TYPE_PIPE

def 继承控制标准流(接口表,标准输入,标准输出,标准错误,控制描述符,控制句柄):
    '在子运行时分配描述符之前编码。返回的缓冲须活到 CreateProcess 返回'
    计数=控制描述符+1
    句柄偏移=4+计数
    字节=bytearray(句柄偏移+计数*句柄字节)
    struct.pack_into('<I',字节,0,计数)
    下标=0
    while 下标<计数:
        struct.pack_into('<Q',字节,句柄偏移+下标*句柄字节,无效句柄)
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
        struct.pack_into('<Q',字节,句柄偏移+描述符*句柄字节,int(句柄))
    return bytes(字节)
