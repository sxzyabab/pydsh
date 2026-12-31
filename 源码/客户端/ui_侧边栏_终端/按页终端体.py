'正文挂上之后才把这一页的终端体建出来，并且按页签留下'
from __future__ import annotations
lazy from dataclasses import dataclass as 数据类
lazy from pywebbridge.元素 import span
lazy from ..ui_基础界面组件 import 组件
lazy from ..ui_侧边栏_右侧 import 页签变了
lazy from .终端体 import 终端体

__all__=['按页终端体','按页终端体规格','读按页终端体规格','新建按页终端体']


################################ 份额 ################################

@数据类(frozen=True)
class 按页终端体规格:
    '一节按页终端包装的只读形状。渲染只读这里'
    标识:str=''


def 读按页终端体规格(属性:dict)->按页终端体规格:
    '''外部份额只在这里读一次。
    属性不是 dict 时抛 TypeError。
    页签 的 tab 里 id 是必需键，作为这一页终端的键。
    window 与其余键忽略。
    '''
    if type(属性) is not dict:
        raise TypeError('按页终端体份额必须是 dict')
    if '页签' not in 属性 or 属性['页签'] is None:
        raise ValueError('按页终端体缺少 页签')
    签=属性['页签'].读()['tab']
    return 按页终端体规格(标识=str(签['id']))


################################ 包装 ################################

class 按页终端体(组件):
    '同一页签反复进出正文时复用已经建好的终端体'
    必需份额=('页签','终端视图')
    __监听事件__=(页签变了,)#页签变了就换这一页的终端体

    def 子组件(自身)->tuple:
        '这一页的终端体占一个坑'
        return (('终端',终端体,自身.属性),)

    def 渲染(自身)->object:
        '根不占布局，终端体的节直接参与侧栏排布'
        return span({'style':'display:contents'},自身.取坑('终端'))


def 新建按页终端体(属性:dict)->按页终端体:
    '调用点入口：只按属性交回组件实例'
    if type(属性) is not dict:
        raise TypeError('按页终端体份额必须是 dict')
    if '页面' not in 属性 or 属性['页面'] is None:
        raise ValueError('按页终端体份额缺少 页面')
    return 按页终端体(属性)
