'只读展示一份预设的组装'
from __future__ import annotations
lazy from dataclasses import dataclass as 数据类
lazy from typing import TYPE_CHECKING as 仅类型检查
lazy from pywebbridge.元素 import div,pre,span
lazy from ..ui_基础界面组件 import 描边图标集
lazy from ..ui_基础界面组件 import 组件
lazy from .浮层 import 浮层,浮层样式表,查看器面板类
lazy from . import 预设名册
lazy from .样式_预设分区 import 样式模块,所有样式 as 查看器样式表
if 仅类型检查:
    from .分区状态 import 分区快照

__all__=[
    '样式模块标识','样式模块','查看器样式表','所有样式','查看说明','查看说明实例','预设查看器',
    '分区快照变了',
]

样式模块标识='预设查看器样式'
#正文区用预设分区样式（agent-preset-section）；浮层几何仍走外部模态.css
所有样式=(*查看器样式表,*浮层样式表)

分区快照变了='agent-preset/section-changed'#分区存储换值后广播


@数据类(frozen=True)
class 查看说明:
    '读取中与读取失败两句'
    读取中:str
    读取失败:str


查看说明实例=查看说明(读取中='正在读取配置…',读取失败='读取配置失败')


class 预设查看器(组件):
    '设置对话框上的组装查看器。关闭时交一个不占布局的空壳'
    必需份额=('分区存储','名册存储','关闭查看')
    __样式表__=所有样式
    __监听事件__=(分区快照变了,)

    def 渲染(自身)->object:
        '打开时给整棵浮层，面板变体用 浮层.查看器面板类；关闭时返回空壳'
        分区快照=自身.属性['分区存储'].读快照()
        标识=分区快照.查看标识
        if 标识=='':
            return span({'style':'display:contents'})
        名册快照=自身.属性['名册存储'].读快照()
        预设条目=预设名册.预设名册工具.取预设条目(名册快照,标识)
        if 预设条目 is not None:
            标题=预设名册.预设名册工具.取预设展示(预设条目).名称
        elif 分区快照.查看标题!='':
            标题=分区快照.查看标题
        else:
            标题=标识
        return 浮层(标题,自身.计算内容(分区快照),自身.关闭,查看器面板类)

    def 关闭(自身,_事件:object=None):
        '交给分区存储关掉'
        自身.属性['关闭查看']()

    def 计算内容(自身,分区快照:分区快照)->object:
        '读取中转圈、失败给说明、读到就给正文'
        状态=分区快照.查看状态
        if 状态=='读取中':
            内容=div({'class':'loading','data-dsh-css':样式模块,'role':'status'},
                描边图标集.加载描边({'size':16}),查看说明实例.读取中)
        elif 状态=='失败':
            说明=分区快照.查看失败
            if 说明=='':
                说明=查看说明实例.读取失败
            内容=div({'class':'error','data-dsh-css':样式模块,'role':'alert'},说明)
        else:
            内容=pre({'class':'viewerCode','data-dsh-css':样式模块},分区快照.查看正文)
        return div({'class':'viewer','data-dsh-css':样式模块},内容)
