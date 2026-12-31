from os.path import relpath as 相对路径#计算一个路径相对另一个路径的写法
from pathlib import PurePosixPath as 正斜杠路径,PureWindowsPath as 窗口路径#判定两种平台的绝对路径
__all__=['utf8字节数','截断utf8字节','保留utf8尾部字节','路径转正斜杠','相对正斜杠路径','去掉绝对路径']#仅中文公开名

def utf8字节数(文本:str)->int:
    '文本按UTF-8编码后的字节数'
    return len(文本.encode('utf-8'))#编码后取长度

def 保留utf8尾部字节(文本:str,最大字节:int)->str:
    '保留文本末尾不超过最大字节的部分，切点落在字符边界；用于只关心最新输出的日志与终端尾部'
    if 最大字节<=0:#预算用尽
        return ''#尾部为空
    数据=文本.encode('utf-8')#整段编码为字节
    if len(数据)<=最大字节:#未超出预算
        return 文本#原样返回
    return 数据[len(数据)-最大字节:].decode('utf-8','ignore')#忽略被切开的续字节

def 截断utf8字节(文本:str,最大字节:int)->str:
    '按UTF-8字节数截断文本，切点落在字符边界，不劈开码点'
    if 最大字节<=0:#预算用尽
        return ''#前缀为空
    数据=文本.encode('utf-8')#整段编码为字节
    if len(数据)<=最大字节:#未超出预算
        return 文本#原样返回
    return 数据[:最大字节].decode('utf-8','ignore')#忽略被切开的码点残字节

def 路径转正斜杠(路径:str)->str:
    '把路径里的反斜杠换成正斜杠，不做其它规范化'
    return 路径.replace('\\','/')#只换分隔符；PureWindowsPath.as_posix 会顺手合并斜杠、去点段，契约不允许

def 相对正斜杠路径(路径:str,起点:str)->str:
    '路径相对起点的写法，分隔符统一为正斜杠；跨盘等算不出相对路径时原样返回路径'
    try:
        return 路径转正斜杠(相对路径(路径,起点))#先算相对路径再统一分隔符
    except ValueError:#Windows 跨盘没有相对路径，与上游 path.relative 一致，原样返回
        return 路径转正斜杠(路径)

def 去掉绝对路径(文本:str)->str:
    '失败说明里去掉盘符路径、根路径和家目录路径'
    def 是绝对路径(词:str)->bool:
        '家目录，或两种平台标准库认可的绝对路径'
        净=词.strip('\'"')#引号是说明文里的标点，不是路径的一部分
        if 净=='~' or 净.startswith('~/'):#家目录
            return True
        return 正斜杠路径(净).is_absolute() or 窗口路径(净).is_absolute()

    return ' '.join(词 for 词 in str(文本).split() if not 是绝对路径(词)).strip()
