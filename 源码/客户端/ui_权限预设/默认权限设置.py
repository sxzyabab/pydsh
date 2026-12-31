'新会话默认权限这一行：从设置描述与权限目录推出答案，并把默认预设写回去'
from __future__ import annotations
lazy from dataclasses import dataclass as 数据类
lazy from typing import TYPE_CHECKING as 仅类型检查
lazy from .异常 import 权限预设错误
lazy from .目录 import 目录变了 as 权限目录变了
lazy from .呈现 import 呈现工具
if 仅类型检查:
    from ...依赖.cordis import 上下文
    from .目录 import 权限预设目录

__all__=[
    '权限设置命名空间','权限设置变了','权限默认选项','权限设置状态','权限预设设置控制器',
]

权限设置命名空间='permission'
权限设置变了='permission-presets/settings/changed'#这一行的快照换了


@数据类(frozen=True)
class 权限默认选项:
    '将来新建会话能选的一档。标识随线协议，标签是产品文字'
    标识:str
    标签:str


@数据类(frozen=True)
class 权限设置状态:
    '这一行的只读快照。unavailable 表示宿主没有这项设置'
    状态:str='idle'
    错误:str|None=None
    可写:bool=False
    当前值:str=''
    选项:tuple=()
    修订:int=0

    def 可用(自身)->bool:
        '宿主没有这项设置时整行不占画面'
        return 自身.状态!='unavailable'

    def 选中项(自身)->权限默认选项|None:
        '当前值对应的那一档，没有就返回 None'
        for 项 in 自身.选项:
            if 项.标识==自身.当前值:
                return 项
        return None


class 权限预设设置控制器:
    '这一行快照的唯一所有者。跟随设置描述与权限目录，并把默认写回去'
    def __init__(自身,上下文:上下文,目录:权限预设目录):
        '记下上下文与进程目录。第一次加载才开始跟随'
        自身.上下文=上下文
        自身.目录=目录
        自身.快照=权限设置状态()
        自身.保存中=False
        自身.已拆除=False
        自身.停跟随=None
        自身.停目录=None

    def 读快照(自身)->权限设置状态:
        '当前快照。两次变化之间是同一个对象'
        return 自身.快照

    def 加载(自身):
        '开始跟随设置与目录，并把当前答案写进快照'
        if 自身.已拆除 is True or 自身.停跟随 is not None:
            return

        def 设置变了(*位置参数:object):
            '设置提交或登记后重算这一行'
            自身.推导()

        def 权限目录已变(*位置参数:object):
            '可选档与默认都跟着目录走'
            自身.推导()

        自身.停跟随=自身.上下文.configForms.订变化(设置变了)
        自身.停目录=自身.上下文.监听(权限目录变了,权限目录已变)
        自身.设(权限设置状态(状态='loading'))
        try:
            自身.目录.加载()
        except Exception as 异常:#目录读不到就把失败留在行上，不让它永远转圈
            自身.失败(异常)
            return
        自身.推导()

    def 选定(自身,预设:str):
        '把一个公布的档写成以后新建会话的默认。保存途中的再次提交丢掉'
        快照=自身.快照
        if 自身.已拆除 is True or 自身.保存中 is True or 快照.状态!='ready':
            return
        if 快照.可写 is not True:
            return
        自身.保存中=True
        自身.设(权限设置状态(
            状态='saving',可写=快照.可写,当前值=快照.当前值,
            选项=快照.选项,修订=快照.修订))
        try:
            设置=自身.上下文.获取服务('settings',False)
            if 设置 is None:
                raise 权限预设错误('设置还没上线：默认权限暂时不能保存')
            设置.按路径改写(
                权限设置命名空间,
                [{'op':'set','path':['defaultPreset'],'value':预设}],
                快照.修订,
            )
        except Exception as 异常:#写入被拒要留在这一行上，不让它穿到桥回调里
            自身.失败(异常)
            return
        finally:
            自身.保存中=False
        自身.推导()

    def 拆除(自身):
        '停止跟随。之后的发布不再改快照'
        if 自身.已拆除 is True:
            return
        自身.已拆除=True
        if 自身.停跟随 is not None:
            自身.停跟随()
            自身.停跟随=None
        if 自身.停目录 is not None:
            自身.停目录()
            自身.停目录=None

    def 推导(自身):
        '从设置描述与目录快照重写这一行。保存途中不覆盖'
        # 设置服务或这项描述不在，整行不可用
        if 自身.已拆除 is True or 自身.保存中 is True:
            return
        设置=自身.上下文.获取服务('settings',False)
        if 设置 is None:
            自身.设(权限设置状态(状态='unavailable'))
            return
        视图=None
        for 描述行 in 设置.描述命名空间(True):
            if 描述行.命名空间==权限设置命名空间:
                视图=描述行
                break
        if 视图 is None:
            自身.设(权限设置状态(状态='unavailable'))
            return
        # 当前档优先用设置里的声明，否则用目录默认
        目录值=自身.目录.读快照()
        if 目录值 is None:
            return#目录还没读到，停在加载态等目录广播
        值体=视图.当前值
        声明=None
        if isinstance(值体,dict):
            声明=值体.get('defaultPreset')
        当前值=目录值.默认预设 if 声明 is None else str(声明)
        选项=tuple(
            权限默认选项(项.标识,呈现工具.展示档位标签(项.标识,项.名称))
            for 项 in 目录值.默认选项)
        已公布=False
        for 项 in 选项:
            if 项.标识==当前值:
                已公布=True
                break
        # 目录没公布当前档就失败，否则写成就绪
        if 已公布 is not True:
            自身.失败(权限预设错误('权限目录没有公布它当前的默认档：'+当前值))
            return
        自身.设(权限设置状态(
            状态='ready',
            可写=设置.可写 is True,
            当前值=当前值,
            选项=选项,
            修订=视图.修订,
        ))

    def 设(自身,快照:权限设置状态):
        '换一份快照并通知。相等就不换也不广播'
        if 自身.快照==快照:
            return
        自身.快照=快照
        自身.上下文.广播(权限设置变了)

    def 失败(自身,错误:object):
        '把失败写进行快照，并保留还能显示的当前值与选项'
        旧=自身.快照
        消息=错误.get('message') if isinstance(错误,dict) else None
        说明=消息 if isinstance(消息,str) else str(错误)
        自身.设(权限设置状态(
            状态='error',错误=说明,可写=旧.可写,
            当前值=旧.当前值,选项=旧.选项,修订=旧.修订))
