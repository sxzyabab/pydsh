'会话标题栏里显示或隐藏变更请求标签页，需要处理时带红点'
from __future__ import annotations
lazy from pywebbridge.元素 import button,span
lazy from ....客户端.ui_基础界面组件 import 组件
lazy from ..会话与工作树.状态 import 判断需要处理
lazy from ..会话与工作树.来源 import 面板变了,可见变了
lazy from .字形 import 变更请求字形
lazy from ..样式_标题按钮 import 所有样式,样式模块

__all__=['标题按钮']


def 判断该显示(快照:object)->bool:
    '有绑定，或目录在检出里，或检查失败，才出现'
    if not isinstance(快照,dict):
        return False
    状态=快照.get('state')
    if not isinstance(状态,dict):
        return False
    if len(状态.get('changeRequests') or [])>0:
        return True
    检出=状态.get('checkout') or {}
    if 检出.get('state') in ('ready','failed'):
        return True
    return 检出.get('state')=='pending' and 状态.get('repository') is not None


def 判断注意(快照:object)->bool:
    '有需要处理的变更请求'
    if not isinstance(快照,dict):
        return False
    请求表=(快照.get('state') or {}).get('changeRequests') or []
    for 请求项 in 请求表:
        if 判断需要处理(请求项):
            return True
    return False


class 标题按钮(组件):
    '按下表示标签页正开着'
    __样式表__=所有样式
    必需份额=('面板','可见','toggle')
    __监听事件__=(面板变了,可见变了)#面板或可见性任一变化都要刷新

    def 取状态(自身)->tuple:
        '可见、注意与按下三个判断都从当前快照读'
        属性=自身.属性
        面板=属性['面板'].读快照()
        可见=判断该显示(面板)
        注意=判断注意(面板)
        按下=属性['可见'].读快照() is True
        return bool(可见),bool(注意),按下

    def 标名(自身,注意:bool)->str:
        '无障碍名随红点有无切换'
        return '本会话的变更请求需要处理' if 注意 else '本会话的变更请求'

    def 渲染(自身)->object:
        '整颗按钮：字形在前，需要处理时带红点。不可见时整颗藏起'
        可见,注意,按下=自身.取状态()
        表={
            'type':'button','class':'按钮 ghost sm trigger',
            'data-dsh-css':样式模块,
            'data-forge-header':'',
            'aria-label':自身.标名(注意),
            'aria-pressed':'true' if 按下 else 'false',
            '被点击时':自身.点击_标题按钮,
        }
        if 可见 is False:
            表['hidden']=''
        子=[]
        if 可见:
            子.append(变更请求字形(tone='open',tinted=False,size=16))
            if 注意:
                子.append(span({'data-dsh-css':样式模块,'class':'dot'}))
        return button(表,*子)

    def 点击_标题按钮(自身,事件:object|None=None):
        '切换标签页，交给份额里的 toggle'
        可见,注意,按下=自身.取状态()
        切换=自身.属性.get('toggle')
        if callable(切换):
            切换(按下)
