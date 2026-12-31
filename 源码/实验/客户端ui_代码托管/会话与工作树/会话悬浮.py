'会话行悬浮卡片里的工作树和最多三个变更请求'
from __future__ import annotations
lazy from pywebbridge.元素 import div
lazy from ....客户端.ui_基础界面组件 import 组件
lazy from .会话列表 import 提取会话事实
lazy from .状态 import 色调文案
lazy from ..差异视图.变更地址 import 读取编号
lazy from ..样式_会话列表 import 所有样式,样式模块
lazy from .来源 import 变更状态变了

__all__=['会话悬浮']


def 事实签名(事实:dict)->tuple:
    '工作树、三条变更请求和剩余数量。这里只算这一轮的文本，不留跨轮状态'
    段=[]
    工作树=事实['worktree']
    if isinstance(工作树,dict):
        起点=工作树.get('from') or (工作树.get('baseCommit') or '')[:7]
        段.append(('树',工作树.get('branch') or '','基于 '+str(起点)))
    显示=事实['changeRequests'][:3]
    for 项事实 in 显示:
        状态=项事实.get('state') or {}
        编号=读取编号({'ref':None,'url':项事实['url']})
        编号前缀='#'+str(编号)+' ' if 编号 is not None else ''
        段.append(('请求',编号前缀+(状态.get('title') or 项事实['url']),色调文案(项事实['tone'])))
    剩下=len(事实['changeRequests'])-len(显示)
    if 剩下>0:
        段.append(('更多','还有 '+str(剩下)+' 个变更请求'))
    return tuple(段)


class 会话悬浮(组件):
    '写出工作树分支和起点，再列出变更请求。多出来的只报数量'
    __样式表__=所有样式
    必需份额=('状态',)
    __监听事件__=(变更状态变了,)

    def 取事实(自身)->dict:
        '列表摘要与共用状态流推出这一行的两段事实'
        属性=自身.属性
        快照=属性['状态'].读快照()
        状态表={}
        if isinstance(快照,dict):
            状态表=快照.get('state') or {}
        return 提取会话事实(属性.get('projectionValues') or {},状态表)

    def 渲染(自身)->object:
        '每条事实一行。多出来的只报数量，没有事实就整块藏起'
        事实=自身.取事实()
        表={'data-dsh-css':样式模块,'class':'hover'}
        if 事实['worktree'] is None and len(事实['changeRequests'])==0:
            表['hidden']=''
            return div(表)
        子项=[]
        for 段 in 事实签名(事实):
            if 段[0]=='更多':
                子项.append(div({'data-dsh-css':样式模块,'class':'hoverMore'},段[1]))
                continue
            主类='hoverBranch' if 段[0]=='树' else 'hoverTitle'
            子项.append(div(
                {'data-dsh-css':样式模块,'class':'hoverItem'},
                div({'data-dsh-css':样式模块,'class':主类},段[1]),
                div({'data-dsh-css':样式模块,'class':'hoverNote'},段[2]),
            ))
        return div(表,*子项)
