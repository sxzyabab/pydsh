from __future__ import annotations
lazy from ..异常 import 表格打不开

__all__=['excel格式']

def excel格式(路径:str)->str:
    '按登记文件名选解析器'
    点=路径.rfind('.')
    后缀='' if 点<0 else 路径[点+1:].lower()
    if 后缀 in ('xlsx','xls','csv','tsv'):
        return 后缀
    raise 表格打不开()
