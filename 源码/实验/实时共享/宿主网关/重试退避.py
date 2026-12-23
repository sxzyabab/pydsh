'一条一直失败的连接的等待表。稳住够久之后，下一次失败从头算'
from __future__ import annotations
__all__=['初始重试退避','重试退避上限毫秒','重试稳定毫秒','下一重试退避','重试已稳住']

初始重试退避={'delayMs':500,'attempt':0}
重试退避上限毫秒=10000
重试稳定毫秒=30000

def 下一重试退避(状态:dict)->dict:
    '失败一次之后，延迟翻倍，到顶就停'
    return {'delayMs':min(状态['delayMs']*2,重试退避上限毫秒),'attempt':状态['attempt']+1}

def 重试已稳住()->dict:
    '连接已经稳住，下一次失败从第一档再来'
    return dict(初始重试退避)
