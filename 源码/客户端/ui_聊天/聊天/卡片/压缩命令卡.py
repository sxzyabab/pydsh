'''压缩命令卡：有检查点就画压缩标记，否则画通用命令卡'''
from __future__ import annotations
lazy from dataclasses import dataclass as 数据类
lazy from pywebbridge.元素 import div
lazy from ....ui_基础界面组件 import 组件
lazy from ..行与项.压缩项 import 压缩项,所有样式 as 压缩项样式
lazy from .泛型命令卡 import 泛型命令卡,所有样式 as 命令卡样式

__all__=[
    '压缩命令卡','压缩命令规格','压缩命令规格读取','所有样式',
]

所有样式=[*压缩项样式,*命令卡样式]


@数据类(frozen=True)
class 压缩命令规格:
    'compaction 空则画命令卡。有值画压缩标记，node 是命令，outcome.text 只补摘要。t 缺席由子卡翻译。'
    种类:str='命令'
    压缩:object=None
    节点:object=None
    回退摘要:object=None
    翻译:object=None


class 压缩命令规格读取:
    '压缩命令卡份额的归一'
    @staticmethod
    def 读压缩命令规格(属性:dict)->压缩命令规格:
        '份额只在这里读一次，渲染只读字段'
        压缩=属性['compaction'] if 'compaction' in 属性 else None
        节点=属性['node'] if 'node' in 属性 and type(属性['node']) is dict else {}
        结局=节点['outcome'] if 'outcome' in 节点 else None
        回退=结局['text'] if type(结局) is dict and 'text' in 结局 else None
        翻译=属性['t'] if 't' in 属性 else None
        if not callable(翻译):
            翻译=None
        if 压缩 is not None:
            return 压缩命令规格(
                种类='压缩',
                压缩=压缩,
                节点=节点,
                回退摘要=回退,
                翻译=翻译,
            )
        return 压缩命令规格(
            种类='命令',
            节点=节点,
            回退摘要=回退,
            翻译=翻译,
        )


class 压缩命令卡(组件):
    '同一张卡。种类由份额决定，渲染器按类换掉那一格'
    __样式表__=所有样式

    def 子组件(自身)->tuple:
        '按种类交出一张子卡。压缩与命令是两类，各自占同一个坑'
        规格=压缩命令规格读取.读压缩命令规格(自身.属性)
        if 规格.种类=='压缩':
            return (('卡',压缩项,{
                'node':规格.压缩,
                'title':'压缩',
                'fallbackSummary':规格.回退摘要,
                't':规格.翻译,
            }),)
        节点=规格.节点
        运行摘要=None
        if 'outcome' not in 节点 or 节点['outcome'] is None:
            运行摘要='正在压缩…'
        return (('卡',泛型命令卡,{
            'node':节点,
            't':规格.翻译,
            'runningSummary':运行摘要,
        }),)

    def 渲染(自身)->object:
        '子卡的坑就是这一张卡的全部内容。渲染器还没建坑时这一轮是空的'
        坑=自身.取坑('卡')
        if 坑 == None:
            return div({'style':'display:contents'})
        return div({'style':'display:contents'},坑)
