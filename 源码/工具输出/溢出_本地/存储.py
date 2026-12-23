'本地溢出文件：私有会话目录、安全路径段、独占写入'
from __future__ import annotations
import os,hashlib,secrets,tempfile,re
from ...基础设施.通用工具 import 建私有目录

默认根=None
安全字符=re.compile(r'^[A-Za-z0-9._-]\Z',re.ASCII)

def 私有根()->str:
    '临时目录下惰性创建的私有目录。名字不可预测，避免别人预先放符号链接'
    global 默认根
    if 默认根 is None:
        默认根=tempfile.mkdtemp(prefix='dsh-spill-')
    return 默认根

def 编码段(原始:str)->str:
    '把未信任字符串编成一个路径段。按 UTF-16 码元转义，和 JS 的 charCodeAt 对齐，不同输入不会撞名'
    if len(原始)==0:
        return '~'
    if 原始=='.':
        return '~002E'
    if 原始=='..':
        return '~002E~002E'
    输出=''
    字节=原始.encode('utf-16-le')
    下标=0
    while 下标<len(字节):
        码元=字节[下标]|(字节[下标+1]<<8)
        字符=chr(码元) if 码元<0xD800 or 码元>0xDFFF else None
        if 字符 is not None and 字符!='~' and 安全字符.match(字符):
            输出+=字符
        else:
            输出+='~'+format(码元,'04X')
        下标+=2
    return 输出

def 会话目录(根目录:str,会话标识:str)->str:
    '会话目录：根目录下的 session-加会话标识哈希'
    哈希=hashlib.sha256(会话标识.encode('utf-8')).hexdigest()[:12]
    return os.path.join(根目录,'session-'+哈希)

def 保存文本文件(根目录:str,会话标识:str,建议名:str,内容:str)->tuple:
    '写入新文件。独占创建，已存在的路径直接失败。返回路径和 UTF-8 字节数'
    目录=会话目录(根目录,会话标识)
    建私有目录(目录)
    路径=os.path.join(目录,secrets.token_hex(6)+'-'+编码段(建议名))
    数据=内容.encode('utf-8')
    标志=os.O_CREAT|os.O_EXCL|os.O_WRONLY
    if os.name=='nt':
        标志|=os.O_BINARY
    描述符=os.open(路径,标志,0o600)
    try:
        os.write(描述符,数据)
    finally:
        os.close(描述符)
    return 路径,len(数据)

__all__=['私有根','编码段','会话目录','保存文本文件']
