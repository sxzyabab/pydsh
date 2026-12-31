'欢迎设置域的确认存储'
from __future__ import annotations
lazy from dataclasses import dataclass
lazy from typing import TYPE_CHECKING as 仅类型检查
lazy from .异常 import 模型设置错误
if 仅类型检查:
    from ...依赖.cordis import 上下文
    from ..ui_设置 import 配置表单

__all__=[
    '欢迎通知设置命名空间','欢迎通知确认字段','欢迎通知版本','欢迎通知变了',
    '欢迎通知阶段','等待阶段','加载中阶段','保存中阶段','就绪阶段','已确认阶段','失败阶段',
    '欢迎通知状态','欢迎通知快照','欢迎通知存储',
]

欢迎通知设置命名空间='ui-settings-general'#产品级界面引导事实的耐久设置域
欢迎通知确认字段='welcomeNoticeVersion'#记下用户已确认到哪一版欢迎说明
欢迎通知版本='2026-09-28.1'#欢迎说明实质变化时才提升；确认按精确相等比较
欢迎通知变了='model-settings/welcome/changed'#欢迎通知快照每次发布后广播


class 欢迎通知阶段:
    '欢迎确认所处的阶段。读法用 isinstance 分支'


@dataclass(frozen=True)
class 等待阶段(欢迎通知阶段):
    '还没开始跟随设置域'


@dataclass(frozen=True)
class 加载中阶段(欢迎通知阶段):
    '设置域还在加载'


@dataclass(frozen=True)
class 保存中阶段(欢迎通知阶段):
    '确认正在写回宿主'


@dataclass(frozen=True)
class 就绪阶段(欢迎通知阶段):
    '设置域读到了，这一版欢迎说明还没确认'


@dataclass(frozen=True)
class 已确认阶段(欢迎通知阶段):
    '宿主里记着当前这一版欢迎说明的确认'


@dataclass(frozen=True)
class 失败阶段(欢迎通知阶段):
    '设置域不可用，或确认没有留在宿主里'
    消息:str=''


@dataclass(frozen=True)
class 欢迎通知状态:
    '欢迎确认的一份宿主快照'
    阶段:欢迎通知阶段=等待阶段()


class 欢迎通知快照:
    '欢迎通知快照的唯一所有者。每次发布后广播一次'

    def __init__(自身,上下文:上下文):
        '状态就长在存储上'
        自身.上下文=上下文
        自身.状态=欢迎通知状态()

    def 读快照(自身)->欢迎通知状态:
        '当前快照。两次发布之间是同一个对象'
        return 自身.状态

    def 发布(自身,状态:欢迎通知状态):
        '换一份快照再广播'
        自身.状态=状态
        自身.上下文.广播(欢迎通知变了)


class 欢迎通知存储:
    '跟着欢迎设置域，把确认写回宿主'

    def __init__(自身,上下文:上下文,作用域:配置表单):
        '等待中的快照，还没跟随'
        自身.上下文=上下文
        自身.作用域=作用域
        自身.存储=欢迎通知快照(上下文)
        自身.保存中=False
        自身.跟随=None

    def 加载(自身):
        '开始跟随作用域，并发布当前答案'
        if 自身.跟随 is None:
            自身.跟随=自身.上下文.configForms.订变化(自身.派生)
        自身.派生()

    def 确认(自身)->bool:
        '把当前欢迎通知版本写进作用域。写完后宿主里有这条确认才算成功'
        自身.保存中=True
        自身.存储.发布(欢迎通知状态(阶段=保存中阶段()))
        try:
            自身.作用域.set(欢迎通知确认字段,欢迎通知版本)
        finally:
            自身.保存中=False
        自身.派生()
        if isinstance(自身.存储.读快照().阶段,已确认阶段) is not True:
            自身.存储.发布(欢迎通知状态(
                阶段=失败阶段(消息='欢迎说明的确认没有留在宿主里')))
            return False
        return True

    def 拆除(自身):
        '停止跟随作用域'
        if 自身.跟随 is not None:
            自身.跟随()
            自身.跟随=None

    def 派生(自身):
        '按作用域状态发布确认与否。保存进行中不覆盖'
        if 自身.保存中:
            return
        范围=自身.作用域.读描述()
        状态名=范围['status']
        if 状态名=='loading':
            自身.存储.发布(欢迎通知状态(阶段=加载中阶段()))
            return
        if 状态名=='unavailable':
            自身.存储.发布(欢迎通知状态(
                阶段=失败阶段(消息='欢迎说明的确认设置不可用')))
            return
        if 状态名=='ready':
            值=None
            if 'value' in 范围:
                值=范围['value']
            已确认=False
            if type(值) is dict and 欢迎通知确认字段 in 值:
                已确认=值[欢迎通知确认字段]==欢迎通知版本
            if 已确认 is True:
                自身.存储.发布(欢迎通知状态(阶段=已确认阶段()))
            else:
                自身.存储.发布(欢迎通知状态(阶段=就绪阶段()))
            return
        raise 模型设置错误('欢迎设置域出现了未定义的状态：'+str(状态名))
