'标题文本归一化与 UTF-8 截断。回退标题是从首条人类消息按词数截出的确定性标题'
from __future__ import annotations
lazy import re
lazy from ...基础设施.通用工具 import 截断utf8字节
lazy from .异常 import 会话标题错误

_OSC=re.compile(r'(?:\x1b\]|\x9d)(?:(?!\x07|\x1b\\)[\s\S])*(?:\x07|\x1b\\|\Z)',re.U)#OSC 序列
_CSI=re.compile(r'(?:\x1b\[|\x9b)[0-?]*[ -/]*[@-~]',re.U)#CSI 序列
_ESC=re.compile(r'\x1b[@-_]',re.U)#两字节 ESC
_控制=re.compile(r'[\x00-\x08\x0b\x0c\x0e-\x1f\x7f-\x9f]',re.U)
_方向=re.compile(r'[\u200b\u200e\u200f\u202a-\u202e\u2060-\u2064\u2066-\u206f\ufeff]',re.U)#不可见方向控制
_空白=re.compile(r'\s+',re.ASCII)#ASCII 空白

class 标题文本工具:
    '标题文本的底层变换：断言预算、清洗控制序列、按 UTF-8 字节截断'
    @staticmethod
    def 断言正整数(名称:str,整数值:object):
        '配置项必须是正整数，布尔值不算'
        if isinstance(整数值,bool) or not isinstance(整数值,int) or 整数值<=0:
            raise 会话标题错误(名称+' 必须是正整数')

    @staticmethod
    def 清洗(输入:str)->str:
        '去掉终端控制与不可见方向字符，把空白压成一行'
        文本=_OSC.sub('',输入,count=0)
        文本=_CSI.sub('',文本,count=0)
        文本=_ESC.sub('',文本,count=0)
        文本=_控制.sub('',文本,count=0)
        文本=_方向.sub('',文本,count=0)
        return _空白.sub(' ',文本,count=0).strip()

    @classmethod
    def 截断utf8(类,输入:str,最大字节:int)->str:
        '按 UTF-8 字节预算截断，不劈开码点'
        类.断言正整数('maxBytes',最大字节)
        return 截断utf8字节(输入,最大字节)

    @classmethod
    def 归一化会话标题(类,输入:str,最大字节:int)->str:
        '清洗后按字节上限截断，再去掉尾部空白'
        return 类.截断utf8(类.清洗(输入),最大字节).rstrip()

    @classmethod
    def 回退会话标题(类,输入:str,最大词数:int,最大字节:int)->str:
        '从首条人类消息按词数截出确定性回退标题'
        类.断言正整数('maxWords',最大词数)
        词语列表=[词语 for 词语 in 类.清洗(输入).split(' ') if 词语!=''][:最大词数]
        return 类.截断utf8(' '.join(词语列表),最大字节).rstrip()
