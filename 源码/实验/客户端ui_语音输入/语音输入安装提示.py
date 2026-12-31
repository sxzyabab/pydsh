'组合包激活后的安装引导。只负责打开详情，不开始下载'
from __future__ import annotations
lazy from typing import TYPE_CHECKING as 仅类型检查
lazy from pywebbridge.元素 import span#不占布局的根
lazy from ...客户端.ui_基础界面组件 import 组件
lazy from .就绪度 import 就绪变了#共享就绪广播
lazy from .语音输入安装对话框 import 语音输入安装对话框
lazy from .样式_语音输入 import 所有样式
if 仅类型检查:
    from .就绪度 import 就绪状态

__all__=['语音输入安装提示']


def 读取字段(对象:object,字段名:str,默认:object=None)->object:
    '字典用键，对象用同名属性'
    if isinstance(对象,dict):
        return 对象[字段名] if 字段名 in 对象 else 默认
    return getattr(对象,字段名,默认)


class 语音输入安装提示(组件):
    '所选本地识别器还要准备时，才显示安装引导'
    __样式表__=所有样式
    必需份额=('就绪',)
    __监听事件__=(就绪变了,)

    def __init__(自身,属性:dict):
        '只存这次阶段的关闭记录'
        super().__init__(属性)
        自身.已关阶段=None#避免同一次阶段反复关闭
        自身.已关需要=None#同上
        自身.阶段=None
        自身.需要=False

    def 读就绪(自身)->就绪状态:
        '读共享就绪'
        return 自身.属性['就绪'].读快照()

    def 找提供方(自身,目录:object)->object:
        '按当前选择找出提供方'
        if 目录 is None:
            return None
        标识=目录.选择.提供方标识
        for 提供方项 in 目录.提供方:
            if 提供方项.标识==标识:
                return 提供方项
        return None

    def 同步就绪(自身):
        '算这一轮的准备阶段与是否需要安装'
        就绪=自身.读就绪()
        提供方=自身.找提供方(就绪.目录)
        阶段=None#还没连上就不当成某个阶段
        if 就绪.已连接 is True and 提供方 is not None:
            阶段=提供方.准备.阶段
        自身.阶段=阶段
        自身.需要=(阶段=='unprepared' and 提供方 is not None and
            提供方.位置=='host-local')

    def 对话框标识(自身)->str:
        '打开态进标识：子组件不跟父级刷新，换标识才重建'
        return '对话框:'+('开' if 自身.需要 else '关')

    def 渲染(自身)->object:
        '引导模态由渲染器安放。检查完成且不需要安装时先关掉'
        自身.同步就绪()
        阶段=自身.阶段
        if 阶段 is not None and 阶段!='checking' and 自身.需要 is False:
            if 自身.已关阶段!=阶段 or 自身.已关需要!=自身.需要:
                自身.已关阶段=阶段
                自身.已关需要=自身.需要
                关闭=自身.属性.get('onDismiss')
                if callable(关闭):
                    关闭()
        子=[]
        坑=自身.取坑(自身.对话框标识())
        if 坑 is not None:
            子.append(坑)
        return span({'style':'display:contents'},*子)

    def 子组件(自身)->tuple:
        '交给共用模态。打开态进标识，换标识就重建一张'
        自身.同步就绪()
        return ((自身.对话框标识(),语音输入安装对话框,{
            'open':自身.需要,
            'needsInstallation':True,
            'onDismiss':自身.属性.get('onDismiss'),
            'onOpenDetails':自身.属性.get('onOpenDetails'),
        }),)
