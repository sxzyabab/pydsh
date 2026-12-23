'JSON 后端的崩溃耐久发布：同目录临时文件 fsync 后改名，POSIX 再同步父目录'
from __future__ import annotations
import os,secrets
from ...基础设施.通用工具 import 建私有目录
__all__=['原子写','同步目录']

def 同步目录(路径:str):
    '把目录项改动落到盘上。Windows 打不开目录做 fsync，这一步跳过'
    if os.name=='nt':
        return
    描述符=os.open(路径,os.O_RDONLY)
    try:
        os.fsync(描述符)
    finally:
        os.close(描述符)

def 原子写(路径:str,数据:str):
    '用完整新内容替换目标文件。改名成功之后若父目录同步失败，新文件可能已经在盘上'
    父目录=os.path.dirname(路径) or '.'
    建私有目录(父目录)
    临时=os.path.join(父目录,'.'+secrets.token_hex(16)+'.tmp')
    标志=os.O_CREAT|os.O_EXCL|os.O_WRONLY
    if os.name=='nt':
        标志|=os.O_BINARY#避免把 JSON 里的换行写成 CRLF
    #先把完整内容写进同目录临时文件并 fsync，中途失败就删掉它
    描述符=os.open(临时,标志,0o600)
    try:
        载荷=数据.encode('utf-8')
        写过字节=0
        while 写过字节<len(载荷):
            写出=os.write(描述符,载荷[写过字节:])
            if 写出<=0:
                raise OSError('临时文件写入没有前进')
            写过字节+=写出
        os.fsync(描述符)
    except Exception:
        os.close(描述符)
        os.remove(临时)
        raise
    os.close(描述符)
    try:
        os.replace(临时,路径)
    except Exception:
        try:
            os.remove(临时)
        except OSError:
            pass#临时可能已经不在；目标文件是否被替换由上面的异常说明
        raise
    同步目录(父目录)
