'整份进程权限目录。斜杠弹出与权限切换按钮共用这一份'
from __future__ import annotations
lazy from dataclasses import dataclass as 数据类
lazy from typing import TYPE_CHECKING as 仅类型检查
lazy from .异常 import 权限预设错误
if 仅类型检查:
    from ...依赖.cordis import 上下文
    from ...交互.权限预设 import 权限目录

__all__=[
    '目录变了','目录失效了','权限预设条目','权限目录快照','读条目列','权限预设目录',
]

目录变了='permission-presets/directory/changed'#目录换了一份，界面醒来重读
目录失效了='permission-presets/directory/invalidated'#旧目录作废，还显示旧选项的弹出要收起


@数据类(frozen=True)
class 权限预设条目:
    '目录里的一档。标识随线协议，说明缺席时是 None'
    标识:str
    名称:str
    说明:object|None=None


@数据类(frozen=True)
class 权限目录快照:
    '一份完整目录的只读形状。默认选项是将来新建会话能选的档'
    选项:tuple
    默认选项:tuple
    默认预设:str

    def 查找(自身,标识:str)->权限预设条目|None:
        '按标识找一档，没有就返回 None'
        for 项 in 自身.选项:
            if 项.标识==标识:
                return 项
        return None


def 读条目列(原始目录:dict,字段名:str)->tuple:
    '目录里的一个条目列。缺席当空，不是 list 或 tuple 就抛'
    原文=原始目录.get(字段名)
    if 原文 is None:
        return ()
    if type(原文) not in (list,tuple):
        raise TypeError('权限目录的 '+字段名+' 必须是 list 或 tuple')
    条目列=[]
    for 项 in 原文:
        if type(项) is not dict:
            raise TypeError('权限目录 '+字段名+' 的每一项必须是 dict')
        标识=str(项['value'])
        名称=项.get('name')
        条目列.append(权限预设条目(
            标识=标识,
            名称=标识 if type(名称) is not str or 名称=='' else 名称,
            说明=项.get('description'),
        ))
    return tuple(条目列)


class 权限预设目录:
    '进程一份权限目录。宿主一报变化就先作废旧值再读新的'
    def __init__(自身,上下文:上下文):
        '先听通知再读，关掉安装与第一次读取之间的空档'
        自身.上下文=上下文
        自身.快照=None
        自身.加载失败=None
        自身.已拆除=False

        def 目录已变(*位置参数:object):
            '宿主说目录变了：先让手上旧选项作废，再读新的一份'
            自身.失效()
            自身.刷新()
        自身.停目录=上下文.监听('permission-presets/catalog-changed',目录已变)
        自身.刷新()

    def 读快照(自身)->权限目录快照|None:
        '当前完整目录。None 表示手上没有可用的一份'
        return 自身.快照

    def 失效(自身):
        '让还握着旧选项的界面一拍'
        if 自身.已拆除 is True:
            return
        自身.上下文.广播(目录失效了)

    def 刷新(自身):
        '向宿主读一份完整目录。读失败就清掉旧值并记下原因'
        if 自身.已拆除 is True:
            return
        try:
            原始目录=自身.上下文.permissionPresets.目录()
            默认预设=自身.上下文.permissionPresets.默认预设
            条目列=[]
            for 项 in 原始目录.选项:
                条目列.append(权限预设条目(
                    标识=项.值,
                    名称=项.名称,
                    说明=项.说明,
                ))
            快照=权限目录快照(
                选项=tuple(条目列),
                默认选项=(),
                默认预设=默认预设,
            )
        except Exception as 错误:#宿主拒绝时手上不能留旧选项
            自身.加载失败=str(错误)
            自身.设(None)
            return
        自身.加载失败=None
        自身.设(快照)

    def 加载(自身)->权限目录快照:
        '取一份完整目录。手上没有就现读一次，仍没有就抛'
        快照=自身.读快照()
        if 快照 is None:
            自身.刷新()
            快照=自身.读快照()
        if 快照 is None:
            raise 权限预设错误('宿主没有给出完整权限目录：'+str(自身.加载失败))
        return 快照

    def 设(自身,快照:权限目录快照|None):
        '换一份目录并通知'
        自身.快照=快照
        自身.上下文.广播(目录变了)

    def 拆除(自身):
        '停止订阅。拆除之后不会再读，也不会再广播'
        if 自身.已拆除 is True:
            return
        自身.已拆除=True
        自身.停目录()
