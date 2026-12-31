'卡片上的耗时和文本度量工具.相对时间'
from __future__ import annotations
lazy from ....客户端.ui_基础界面组件 import 文本度量工具

__all__=['格式化耗时','格式化多久']


def 格式化耗时(毫秒:int|float)->str:
    '按小时、分钟或秒格式化'
    总秒数=round(毫秒/1000)
    小时数=总秒数//3600
    分钟数=总秒数%3600//60
    秒数=总秒数%60
    if 小时数>0:
        return str(小时数)+' 小时 '+str(分钟数)+' 分'
    if 分钟数>0:
        return str(分钟数)+' 分 '+str(秒数)+' 秒'
    return str(秒数)+' 秒'


def 格式化多久(文本:str,现在:int|float)->str|None:
    'ISO 时间离现在多久。解析不了则 None'
    from datetime import datetime
    try:
        时刻=datetime.fromisoformat(文本.replace('Z','+00:00')).timestamp()*1000
    except ValueError:
        return None
    相对=文本度量工具.相对时间(时刻,现在)
    单位=相对['unit']
    数量=相对['n']
    if 单位=='now':
        return '刚刚'
    if 单位=='minutes':
        return str(数量)+' 分钟前'
    if 单位=='hours':
        return str(数量)+' 小时前'
    if 单位=='days':
        return str(数量)+' 天前'
    if 单位=='months':
        return str(数量)+' 个月前'
    if 单位=='years':
        return str(数量)+' 年前'
    return None
