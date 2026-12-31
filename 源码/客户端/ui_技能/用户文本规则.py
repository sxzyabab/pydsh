'原文里已确认的技能名。斜杠和词边界保持原文'
from __future__ import annotations
lazy import re

__all__=['技能引用规则']

斜杠技能名正则=re.compile(r'(?<!\S)/([A-Za-z0-9_-]+)(?!\S)')#前后是空白或文本两端才算整词

class 技能引用工具:
    '原文里已确认的斜杠技能名'

    @staticmethod
    def 查技能引用(文本:str,起点:int,上下文:dict)->dict|None:
        '最近的已确认斜杠技能名，保留原来的词边界'
        已确认=上下文['read']('skillNames')#已确认名字表，缺席表示一条都没确认
        if not 已确认:
            return None
        命中=斜杠技能名正则.search(文本,起点)
        while 命中 is not None:
            名称=命中.group(1)
            if 名称 in 已确认:
                return {
                    'id':'skill',
                    'start':命中.start(),
                    'end':命中.end(),
                    'data':{'name':名称},
                }
            命中=斜杠技能名正则.search(文本,命中.end())
        return None

技能引用规则={
    'id':'skill',
    'order':20,
    'match':技能引用工具.查技能引用,
}
