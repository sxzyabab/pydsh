'标题文本归一化与 UTF-8 截断。回退标题是从首条人类消息按词数截出的确定性标题'
import re
from ...基础设施.通用工具 import 截断utf8字节
from .异常 import 会话标题错误,会话标题无效错误

_OSC=re.compile(r'(?:\x1b\]|\x9d)(?:(?!\x07|\x1b\\)[\s\S])*(?:\x07|\x1b\\|\Z)',re.U)#OSC 序列
_CSI=re.compile(r'(?:\x1b\[|\x9b)[0-?]*[ -/]*[@-~]',re.U)#CSI 序列
_ESC=re.compile(r'\x1b[@-_]',re.U)#两字节 ESC
_控制=re.compile(r'[\x00-\x08\x0b\x0c\x0e-\x1f\x7f-\x9f]',re.U)
_方向=re.compile(r'[\u200b\u200e\u200f\u202a-\u202e\u2060-\u2064\u2066-\u206f\ufeff]',re.U)#不可见方向控制
_空白=re.compile(r'\s+',re.ASCII)#ASCII 空白

def _断言正整数(名称,整数值):
    '断言正整数配置'
    if isinstance(整数值,bool) or not isinstance(整数值,int) or 整数值<=0:
        raise 会话标题错误(名称+' 必须是正整数')

def _清洗标题(输入):
    '去掉控制并压成一行'
    文本=_OSC.sub('',输入,count=0)
    文本=_CSI.sub('',文本,count=0)
    文本=_ESC.sub('',文本,count=0)
    文本=_控制.sub('',文本,count=0)
    文本=_方向.sub('',文本,count=0)
    文本=_空白.sub(' ',文本,count=0).strip()
    return 文本

def 截断标题utf8(输入,最大字节):
    '按 UTF-8 字节预算截断，不劈开码点'
    _断言正整数('maxBytes',最大字节)
    return 截断utf8字节(输入,最大字节)

def 归一化会话标题(输入,最大字节):
    '归一化一条标题并强制字节上限'
    return 截断标题utf8(_清洗标题(输入),最大字节).rstrip()

def 回退会话标题(输入,最大词数,最大字节):
    '从首条人类消息派生回退标题'
    _断言正整数('maxWords',最大词数)
    词语列表=_清洗标题(输入).split(' ')
    词语列表=[词语 for 词语 in 词语列表 if 词语!=''][:最大词数]
    return 截断标题utf8(' '.join(词语列表),最大字节).rstrip()
