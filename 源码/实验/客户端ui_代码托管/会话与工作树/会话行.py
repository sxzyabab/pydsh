'会话行时间后面的工作树图标和变更请求状态图标'
from __future__ import annotations
lazy from pywebbridge.元素 import span
lazy from ....客户端.ui_基础界面组件 import 组件
lazy from .会话列表 import 提取会话事实
lazy from ..骨架.字形 import 变更请求字形
lazy from .状态 import 色调文案
lazy from ..样式_会话列表 import 所有样式,样式模块
lazy from .来源 import 变更状态变了

__all__=['会话行']


class 会话行(组件):
    '工作树图标在前。最需要关注的变更请求用自己的色调'
    __样式表__=所有样式
    必需份额=('状态',)
    __监听事件__=(变更状态变了,)

    def 取事实(自身)->dict:
        '列表摘要与共用状态流推出这一行的事实'
        属性=自身.属性
        快照=属性['状态'].读快照()
        状态表={}
        if isinstance(快照,dict):
            状态表=快照.get('state') or {}
        return 提取会话事实(属性.get('projectionValues') or {},状态表)

    def 取第一(自身,事实:dict)->dict|None:
        '最需要关注的一条变更请求'
        return 事实['changeRequests'][0] if len(事实['changeRequests'])>0 else None

    def 要画(自身,事实:dict,第一:dict|None)->bool:
        '没有工作树也没有变更请求就藏起'
        return 事实['worktree'] is not None or 第一 is not None

    def 取检查(自身,第一:dict|None)->str|None:
        '检查汇总是检查点唯一的来源'
        if 第一 is None or 第一['state'] is None:
            return None
        return 第一['state'].get('checksRollup')

    def 渲染(自身)->object:
        '字形在前，检查结果挂在右下。没有内容就整颗藏起'
        事实=自身.取事实()
        第一=自身.取第一(事实)
        表={'data-dsh-css':样式模块,'class':'icon'}
        if 自身.要画(事实,第一) is False:
            表['hidden']=''
            return span(表)
        if 第一 is not None:
            表['title']=色调文案(第一['tone'])
        elif 事实['worktree'] is not None:
            表['title']='在自己的工作树中'
        子=[]
        if 第一 is not None:
            子.append(变更请求字形(
                tone=第一['tone'],
                tinted=第一['tone'] in ('merged','closed'),
                size=15,
            ))
        检查=自身.取检查(第一)
        if 第一 is not None and 第一['tone'] in ('open','blocked','draft') and 检查 in ('pending','success','failure'):
            子.append(span({'data-dsh-css':样式模块,'class':'dot','data-checks':检查}))
        return span(表,*子)
