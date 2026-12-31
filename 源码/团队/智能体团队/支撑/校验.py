from __future__ import annotations
lazy import re
lazy from ..异常 import 团队参数非法

__all__=['入参校验工具','写入范围']

盘符前缀=re.compile(r'^[a-z]:',re.I|re.ASCII)

class 入参校验工具:
    '入参规范化：必填文本'

    @staticmethod
    def 必填文本(值:str,字段:str,最大长度:int)->str:
        '规范化一条必填的人工撰写字符串'
        文本=值.strip()
        if len(文本)==0:
            raise 团队参数非法(f'{字段} 不能为空')
        if len(文本)>最大长度:
            raise 团队参数非法(f'{字段} 超过了 {最大长度} 个字符')
        return 文本

def 写入范围(值:str)->str:
    '规范化一个工作区相对路径前缀，不把它当锁'
    规范化=值.replace('\\','/')
    while 规范化.startswith('./'):
        规范化=规范化[2:]
    规范化=规范化.rstrip('/')
    分段=规范化.split('/')
    if (len(规范化)==0 or 规范化.startswith('/') or 盘符前缀.match(规范化) is not None
            or any(段 in ('','.','..') for 段 in 分段)):
        raise 团队参数非法(f'写范围非法 {值!r}')
    return 规范化
