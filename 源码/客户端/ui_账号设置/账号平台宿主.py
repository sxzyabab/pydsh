'shell.overlay 上的共享原生平台页'
from __future__ import annotations
from dataclasses import dataclass as 数据类
from pywebbridge.元素 import span,元素
from ..ui_基础界面组件 import 组件
from .平台页 import 平台页变了
from .平台覆盖层 import 平台覆盖层,所有样式 as 平台覆盖层样式

__all__=['账号平台宿主','账号平台宿主规格','读账号平台宿主规格','所有样式']

所有样式=平台覆盖层样式


@数据类(frozen=True)
class 账号平台宿主规格:
    '''平台页请求这一轮的只读形状。
    账号操作里的平台页读取缺席或不可调用时没有请求；
    快照不是 dict 时也按没有请求，覆盖层随之不画；
    closePage 缺席或不可调用时返回钮什么都不做。
    '''
    请求:object=None
    关闭回调:object=None


def 读账号平台宿主规格(属性:dict)->账号平台宿主规格:
    '外部份额只在这里读一次，渲染只读字段'
    请求=None
    读=属性['账号操作'].读平台页
    if 读 != None and callable(读):
        快照=读()
        if type(快照) is dict:
            请求=快照
    关闭=属性['closePage'] if 'closePage' in 属性 else None
    if 关闭 == None or not callable(关闭):
        关闭=None
    return 账号平台宿主规格(请求=请求,关闭回调=关闭)


class 账号平台宿主(组件):
    '没有请求时不画。有请求时交出整窗平台容器'
    必需份额=('账号操作',)
    __样式表__=所有样式
    __监听事件__=(平台页变了,)

    def 渲染(自身)->元素:
        '请求在就画出整窗容器，否则交一个不占布局的空壳'
        规格=读账号平台宿主规格(自身.属性)
        if 规格.请求 is None:
            return span({'style':'display:contents'})
        return 平台覆盖层({'onClose':规格.关闭回调})
