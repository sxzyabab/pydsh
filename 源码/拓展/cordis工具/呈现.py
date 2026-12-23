from __future__ import annotations
from .异常 import 巡检错误

__all__=['巡检错误','呈现列表调用','呈现查询调用']

def 呈现列表调用()->dict:
    '提供方目录巡检的可回放通用调用卡片'
    return {'card':'generic','kind':'read','title':'列出 Cordis 检视提供方'}

def 呈现查询调用(参数:dict)->dict:
    '一次提供方查询的可回放通用调用卡片'
    return {'card':'generic','kind':'read','title':f'Query Cordis {参数["platform"]} {参数["provider"]}.{参数["method"]}'}
