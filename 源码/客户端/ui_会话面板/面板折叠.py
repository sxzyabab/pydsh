'分区列表末行的折叠控件'
from __future__ import annotations
lazy from dataclasses import dataclass as 数据类
lazy from pywebbridge.元素 import button,div,span,text
lazy from ..ui_基础界面组件 import 组件
lazy from ..ui_基础界面组件 import 具名图标

__all__=['面板折叠','折叠规格','折叠规格工具']


@数据类(frozen=True)
class 折叠规格:
    '''折叠控件这一轮要画的东西。
    expanded 缺席或不是 true 时按收起。
    label 缺席时是空串；name 缺席时取 label，用于无障碍名。
    onToggle 缺席时按钮不响应。
    '''
    展开:bool
    标签:str
    无障碍名:str
    切换折叠:object


class 折叠规格工具:
    '折叠控件这一轮的规格读取'

    @staticmethod
    def 读折叠规格(属性:dict)->折叠规格:
        '把工厂份额读成规格。只读一次'
        展开=属性.get('expanded') is True
        标签=''
        if 属性.get('label') is not None:
            标签=str(属性['label'])
        名=标签
        if 属性.get('name') is not None:
            名=str(属性['name'])
        切换=属性.get('onToggle')
        return 折叠规格(展开=展开,标签=标签,无障碍名=名,切换折叠=切换)


class 面板折叠(组件):
    '展开或收起列表里被挡住的行。行是根，箭头与文字在一颗按钮里'

    def 渲染(自身)->object:
        '箭头在前、文字在后的一颗按钮；行样式由面板样式表选中根'
        规格=折叠规格工具.读折叠规格(自身.属性)
        if 规格.展开 is True:
            图=具名图标.上chevron14({})
        else:
            图=具名图标.下chevron14({})
        return div({'data-session-panel-row':'fold'},
            button({
                'type':'button',
                'data-row-part':'body',
                'aria-expanded':'true' if 规格.展开 else 'false',
                'aria-label':规格.无障碍名,
                '被点击时':自身.切换,
            },span({'data-row-part':'icon','aria-hidden':'true'},图),
                span({'data-row-part':'content'},text(规格.标签))))

    def 切换(自身,事件:object|None=None):
        '交给调用方。没有回调就什么都不做'
        回调=折叠规格工具.读折叠规格(自身.属性).切换折叠
        if 回调 != None:
            回调()
        return None
