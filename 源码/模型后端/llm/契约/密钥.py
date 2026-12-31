'格式良好的提供方 API 密钥的唯一定义'
from __future__ import annotations
lazy import re
lazy from dataclasses import dataclass as 数据类

__all__=('合法密钥','密钥判定','密钥工具')#仅中文公开名

合法密钥=re.compile(r'^[\x21-\x7E]+\Z')#可打印 ASCII，不含空格

@数据类(frozen=True)
class 密钥判定:
    '一条密钥能否放进 HTTP 头。通过时修剪后密钥是去掉两端空白的密钥'
    通过:bool
    原因:str=None
    修剪后密钥:str=None

class 密钥工具:
    'API 密钥文本判定的静态操作'
    @staticmethod
    def 规范化密钥(原始:str)->密钥判定:
        '判定一条已提供 API 密钥，先修剪两端空白'
        修剪后=原始.strip()
        if len(修剪后)==0:
            return 密钥判定(False,'empty')
        if not 合法密钥.search(修剪后):
            return 密钥判定(False,'illegalCharacters')
        return 密钥判定(True,修剪后密钥=修剪后)
