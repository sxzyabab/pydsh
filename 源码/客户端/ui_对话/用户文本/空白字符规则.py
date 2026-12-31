'空白候选和引用候选共用游标、优先级和事实缓存'
from __future__ import annotations
lazy import re

__all__=['合并空白规则','修剪空白规则']


class 空白规则工具:
    '空白候选的匹配与原文片段构造'

    @staticmethod
    def 替换(文本:str,起:int,止:int,显示:str)->dict:
        '一段原文配上只用于显示的文字'
        return {'id':'text','start':起,'end':止,'data':{'text':文本[起:止],'display':显示}}

    @staticmethod
    def 匹配连续空白(文本:str,从:int,上下文:dict)->dict|None:
        '下一处会收成一个空格的空白。单个空格和已在空白里的游标跳过'
        if not 上下文['read']('collapseWhitespace'):
            return None
        匹配=连续空白样式.search(文本,从)
        while 匹配 is not None:
            起点=匹配.start()
            if (起点>0 and 文本[起点-1].isspace()) or 匹配.group(0)==' ':
                匹配=连续空白样式.search(文本,匹配.end())
                continue
            return 空白规则工具.替换(文本,起点,起点+len(匹配.group(0)),' ')
        return None

    @staticmethod
    def 匹配修剪(文本:str,从:int,上下文:dict)->dict|None:
        '文档两端的空白。同一起点时比连续空白更优先'
        if not 上下文['read']('trimWhitespace'):
            return None
        if 从==0:
            前导=前导空白样式.match(文本)
            if 前导 is not None:
                return 空白规则工具.替换(文本,0,len(前导.group(0)),'')
        起点=len(文本)
        while 起点>0 and 文本[起点-1].isspace():
            起点-=1
        if 起点==len(文本) or 起点<从:
            return None
        return 空白规则工具.替换(文本,起点,len(文本),'')


连续空白样式=re.compile(r'\s+')
前导空白样式=re.compile(r'^\s+')

合并空白规则={
    'id':'text.collapse-whitespace',
    'order':1010,
    'match':空白规则工具.匹配连续空白,
}
修剪空白规则={
    'id':'text.trim-whitespace',
    'order':1000,
    'match':空白规则工具.匹配修剪,
}
