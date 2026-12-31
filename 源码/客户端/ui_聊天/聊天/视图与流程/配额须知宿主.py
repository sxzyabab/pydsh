'配额须知宿主。全窗口只有一条额度须知，离开聊天面板也不丢掉'
from __future__ import annotations
lazy from dataclasses import dataclass as 数据类
lazy from pywebbridge.元素 import button,div,text
lazy from ....ui_基础界面组件 import 组件

__all__=['配额须知宿主']

额度用尽文='当前请求的额度已用尽'
须知变了='chat/quota'#额度须知存储广播


@数据类(frozen=True)
class 配额须知规格:
    '须知空不显示。code 缺席为 None，链仍可凭消息认领。dismissNotice 与 renderSlotChain 只在可调用时用。'
    须知:object=None
    须知码:object=None
    有链:bool=False
    可关:bool=False
    消息:str=额度用尽文


class 配额须知规格读取:
    '额度须知份额的归一'
    @staticmethod
    def 读配额须知规格(属性:dict)->配额须知规格:
        '份额只在这里读一次，渲染只读字段'
        须知源=属性['须知'] if '须知' in 属性 else None
        须知=须知源.读快照() if 须知源 is not None else None
        码=须知['code'] if type(须知) is dict and 'code' in 须知 else None
        关=属性['dismissNotice'] if 'dismissNotice' in 属性 else None
        链=属性['renderSlotChain'] if 'renderSlotChain' in 属性 else None
        return 配额须知规格(
            须知=须知,
            须知码=码,
            有链=callable(链),
            可关=callable(关),
            消息=额度用尽文,
        )

    @staticmethod
    def 展开链(值:object)->list:
        '链结果摊平成描述列表。字符串包成文本，其余原样'
        if 值 is None:
            return []
        if type(值) is str:
            return [text(值)]
        if type(值) in (list,tuple):
            列=[]
            for 项 in 值:
                列.extend(配额须知规格读取.展开链(项))
            return 列
        return [值]


class 配额须知宿主(组件):
    '全窗口只有一条额度须知。没有须知时根为空'
    __监听事件__=(须知变了,)#须知变化后只换这一条

    def 渲染(自身)->object:
        '链上认领优先，否则显示额度用尽的默认行'
        规格=配额须知规格读取.读配额须知规格(自身.属性)
        属性={'class':'quota-notice'}
        if 规格.须知 is None:
            return div(属性)
        链=None
        if 规格.有链:
            业主={
                'code':规格.须知码,
                'message':规格.消息,
                'dismiss':自身.属性['dismissNotice']
                if 'dismissNotice' in 自身.属性 else None,
                'keepOpen':自身.属性['keepNoticeOpen']
                if 'keepNoticeOpen' in 自身.属性 else None,
            }
            链=配额须知规格读取.展开链(自身.属性['renderSlotChain']('shell.quota-notice',业主))
        if len(链)>0:
            return div(属性,*链)
        子=[text(规格.消息)]
        if 规格.可关:
            子.append(button({
                'type':'button',
                '被点击时':自身.关掉,
            },text('关闭')))
        return div(属性,div({'role':'status'},*子))

    def 关掉(自身,事件:object=None):
        '关掉这条额度须知'
        回调=自身.属性['dismissNotice'] if 'dismissNotice' in 自身.属性 \
            else None
        if callable(回调):
            回调()
