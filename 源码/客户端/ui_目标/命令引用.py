'确认过的命令只显示成引用方框，不负责执行'
from __future__ import annotations
lazy from dataclasses import dataclass as 数据类
lazy from pywebbridge.元素 import span
lazy from ..ui_基础界面组件 import 引用方框
lazy from ..ui_基础界面组件 import 组件

__all__=['命令引用','命令引用规格']


@数据类(frozen=True)
class 命令引用规格:
    '引用方框要读的字段。标签是斜杠加命令名，标题是原文'
    标签:str
    标题:str

    @classmethod
    def 从属性(类,属性:dict)->命令引用规格:
        '''原文节点收成引用方框规格。
        node、node.data、node.data.name 缺席时抛 KeyError，文本工厂保证都给。
        raw 是这一段原文；缺席或为 None 时标题为空串，表示刷新后已对不上原文。
        '''
        名称=属性['node']['data']['name']
        原文=属性['raw'] if 'raw' in 属性 else None
        return 类(
            标签='/'+str(名称),
            标题='' if 原文 is None else str(原文),
        )

    def 份额(自身)->dict:
        '引用方框的份额。没有激活回调，画出来不可点'
        return {
            'appearance':'command',
            'label':自身.标签,
            'title':自身.标题,
        }


class 命令引用(组件):
    '一条确认过的命令原文，外观与其它引用方框一致'
    必需份额=('node',)

    def 子组件(自身)->tuple:
        '显示态的引用方框。没有激活回调，画出来不可点'
        规格=命令引用规格.从属性(自身.属性)
        return (('引用框',引用方框,规格.份额()),)

    def 渲染(自身)->object:
        '方框由渲染器建好，这里只把它的坑放进本组件'
        return span({'style':'display:contents'},自身.取坑('引用框'))
