'会话行要显示的工作树和变更请求，来自列表摘要和共用的状态流'
from __future__ import annotations
lazy from .状态 import 推导色调

__all__=['提取会话事实']

紧急={'blocked':0,'open':1,'draft':2,'unknown':3,'merged':4,'closed':5}
没有={'worktree':None,'changeRequests':()}


def 提取会话事实(投影值:object,状态表:object)->dict:
    '从列表里的投影值推出这一行要画的事实。都没有就共用空值'
    if not isinstance(投影值,dict):
        投影值={}
    工作树=投影值.get('forgeWorktree')
    绑定=投影值.get('forgeChangeRequests') or []
    变更=[]
    for 绑定项 in 绑定:
        if 绑定项.get('dismissed'):
            continue
        状态=状态表.get(绑定项['url']) if isinstance(状态表,dict) else None
        变更.append({'url':绑定项['url'],'state':状态,'tone':推导色调(状态)})
    变更.sort(key=lambda 变更项:紧急[变更项['tone']])
    if 工作树 is None and len(变更)==0:
        return 没有
    return {'worktree':工作树,'changeRequests':tuple(变更)}
