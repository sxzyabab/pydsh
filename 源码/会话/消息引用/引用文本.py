'显式 Markdown 引用行的识别和解码'
from __future__ import annotations
lazy import re
lazy from dataclasses import dataclass as 数据类

__all__=['引用文本工具','查找消息引用区间']

@数据类(frozen=True)
class 引用区间:
    '一段连续显式引用在原文里的区间'
    起点:int
    终点:int

换行=re.compile(r'\r\n?')
标记=re.compile(r'^ {0,3}>[ \t]?',re.MULTILINE)
区间=re.compile(r'^ {0,3}>[^\r\n]*(?:\r?\n {0,3}>[^\r\n]*)*',re.MULTILINE)


class 引用文本工具:
    '围绕显式 Markdown 引用行解码的操作'

    @staticmethod
    def 解码引用文本(文本:str)->str:
        '每一行去掉一个引用标记。换行收成换行符'
        return 标记.sub('',换行.sub('\n',文本))


def 查找消息引用区间(文本:str)->list:
    '连续的显式引用行。行内大于号仍是普通文字'
    结果=[]
    for 匹配 in 区间.finditer(文本):
        if 引用文本工具.解码引用文本(匹配.group(0)).strip()=='':
            continue
        结果.append(引用区间(匹配.start(),匹配.end()))
    return 结果
