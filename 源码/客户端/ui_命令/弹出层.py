'''一场会话的弹出壳：状态、状态的唯一所有者，以及驱动它的控制器。

状态是 frozen 值对象，换值即换对象并广播；控制器只读最新一份、算出下一份再交回存储。'''
from __future__ import annotations
from collections.abc import Callable as 可调用
from dataclasses import dataclass as 数据类,replace as 换字段
from typing import TYPE_CHECKING as 仅类型检查
from .约定 import 菜单片段,键入片段,弹出选定规格,选定选项
from .选项组 import 选项表工具
if 仅类型检查:
    from ...依赖.cordis import 上下文

__all__=[
    '弹出变了','待定阶段','就绪阶段','失败阶段',
    '弹出状态','弹出存储','弹出绑定','弹出选定控制器',
    '过滤选项',
]

弹出变了='commands/popup/changed'#弹出存储换值后广播

待定阶段='pending'#选项还在拉
就绪阶段='ready'#选项已经落定，可以移动与选中
失败阶段='failed'#上一次拉取失败，可以重试

def 过滤选项(选项表:tuple|list,搜索:str,模式:str='substring')->tuple:
    '空搜索保留分组顺序。子串匹配标签和说明；fuzzy-label 在每组内按名称排序'
    return 选项表工具.过滤(选项表,搜索,模式)


@数据类(frozen=True)
class 弹出状态:
    '当前弹出壳的整份状态。选项表存未过滤的那一份，过滤每次现算'
    打开:bool=False
    命令:str|None=None
    阶段:str=待定阶段
    选项:tuple=()
    搜索:str=''
    搜索文字:object|None=None
    搜索模式:str='substring'
    高亮:int=0
    提交中:bool=False
    确认:选定选项|None=None
    已认:bool=False
    错误:str|None=None

    def 过滤后行表(自身)->tuple:
        '按当前搜索词过滤后的行。空搜索就是整份'
        return 选项表工具.过滤(自身.选项,自身.搜索,自身.搜索模式)

    def 可移动(自身)->bool:
        '就绪且没在提交、没停在风险门上时，高亮才可以动'
        if 自身.打开 is not True or 自身.阶段!=就绪阶段:
            return False
        return 自身.提交中 is not True and 自身.确认 is None

    def 停在高亮(自身)->弹出状态:
        '指针停在这一行。超出过滤后的行数就原样交回'
        if 自身.可移动() is not True:
            return 自身
        行数=len(自身.过滤后行表())
        if 自身.高亮<0 or 自身.高亮>=行数:
            return 自身
        return 换字段(自身,高亮=自身.高亮)


class 弹出存储:
    '一场会话弹出壳状态的唯一所有者。变化用 context 广播'
    事件名=弹出变了

    def __init__(自身,上下文:上下文):
        '播种关闭态'
        自身.上下文=上下文
        自身.状态=弹出状态()

    def 读快照(自身)->弹出状态:
        '当前状态。两次变化之间是同一个对象'
        return 自身.状态

    def 设(自身,下一:弹出状态):
        '换一份状态并广播'
        自身.状态=下一
        自身.上下文.广播(自身.事件名)

    def 关(自身):
        '回到关闭态并广播'
        自身.设(弹出状态())


class 弹出绑定:
    '一次打开捕获的命令、规格、会话上下文与令牌。晚到的拉取按对象身份核对'
    def __init__(自身,命令:str,规格:object,上下文:object,片段:object):
        '照存这一轮的四样'
        自身.命令=命令
        自身.规格=规格
        自身.上下文=上下文
        自身.片段=片段


class 弹出选定控制器:
    '一场会话的弹出壳。晚到的拉取和结算对不上当前绑定时什么都不写'
    def __init__(自身,依赖:dict):
        '记下消费令牌和还焦，并播种关闭态'
        自身.依赖=依赖
        自身.存储=弹出存储(依赖['ctx'])
        自身.绑定=None

    def open(自身,命令:str,规格:object,上下文:object,片段:object):
        '打开壳，并按这次规格拉一次选项'
        绑定=弹出绑定(命令,规格,上下文,片段)
        自身.绑定=绑定
        下一=换字段(
            弹出状态(),
            打开=True,
            命令=命令,
            搜索文字=规格.取搜索文字(),
            搜索模式=规格.搜索模式,
        )
        自身.存储.设(下一)
        自身._装载(绑定)

    def _装载(自身,绑定:弹出绑定):
        '同一次打开只拉一次。绑定已经换过就丢掉结果'
        try:
            选项表=绑定.规格.选项(绑定.上下文,None)
        except Exception as 错误:
            if 自身.绑定 is not 绑定:
                return
            自身.依赖['ctx'].日志.警告(
                'ui-commands: 弹出选项读取失败 command='+str(绑定.命令),错误)
            当前=自身.存储.读快照()
            自身.存储.设(换字段(
                当前,阶段=失败阶段,选项=(),高亮=0,错误=str(错误)))
            return
        if 自身.绑定 is not 绑定:
            return
        选项=tuple(选定选项.解析(行) for 行 in 选项表)
        当前=自身.存储.读快照()
        #选项里已标 active 的那一行成为高亮，没有就停在第一行
        高亮=0
        下标=0
        找到=False
        for 行 in 当前.过滤后行表():
            if 行.已选中:
                高亮=下标
                找到=True
                break
            下标+=1
        if 找到 is False:
            高亮=0
        自身.存储.设(换字段(
            当前,阶段=就绪阶段,选项=选项,高亮=高亮,错误=None))

    def retry(自身):
        '失败后再拉一次。搜索文字保留'
        绑定=自身.绑定
        态=自身.存储.读快照()
        if 绑定 is None or 态.打开 is not True or 态.阶段!=失败阶段:
            return
        自身.存储.设(换字段(态,阶段=待定阶段,错误=None))
        自身._装载(绑定)

    def setSearch(自身,搜索:str):
        '只改本地过滤文字，并把高亮放回过滤结果的第一行'
        态=自身.存储.读快照()
        if 态.打开 is not True or 态.提交中 is True or 态.确认 is not None:
            return
        if 搜索==态.搜索:
            return
        自身.存储.设(换字段(态,搜索=搜索,高亮=0))

    def move(自身,方向:int):
        '在过滤后的行之间循环移动高亮'
        态=自身.存储.读快照()
        if 态.可移动() is not True:
            return
        行数=len(态.过滤后行表())
        if 行数==0:
            return
        自身.存储.设(换字段(态,高亮=(态.高亮+方向+行数)%行数))

    def highlight(自身,下标:int):
        '指针悬停直接指定高亮'
        态=自身.存储.读快照()
        if 态.可移动() is not True:
            return
        if 下标<0 or 下标>=len(态.过滤后行表()) or 下标==态.高亮:
            return
        自身.存储.设(换字段(态,高亮=下标))

    def select(自身,下标:int):
        '有风险确认就先停在确认，否则结算这一行'
        绑定=自身.绑定
        态=自身.存储.读快照()
        if 绑定 is None or 态.可移动() is not True:
            return
        行表=态.过滤后行表()
        if 下标<0 or 下标>=len(行表):
            return
        选项=行表[下标]
        if 选项.确认 is not None:
            自身.存储.设(换字段(态,确认=选项,已认=False,错误=None))
            return
        自身._结算(绑定,选项)

    def acknowledge(自身,已认:bool):
        '记下风险勾选'
        态=自身.存储.读快照()
        if 态.打开 is not True or 态.提交中 is True or 态.确认 is None:
            return
        if 态.已认 is 已认:
            return
        自身.存储.设(换字段(态,已认=已认))

    def cancelConfirmation(自身):
        '取消风险门，回到仍开着的选项列表'
        态=自身.存储.读快照()
        if 态.打开 is not True or 态.提交中 is True or 态.确认 is None:
            return
        自身.存储.设(换字段(态,确认=None,已认=False))

    def confirm(自身):
        '勾选之后才结算被拦住的那一行'
        绑定=自身.绑定
        态=自身.存储.读快照()
        if 绑定 is None or 态.打开 is not True or 态.提交中 is True:
            return
        if 态.确认 is None or 态.已认 is not True:
            return
        自身._结算(绑定,态.确认)

    def _结算(自身,绑定:弹出绑定,选项:选定选项):
        '业务选中成功后消费草稿并关闭。失败留在卡片上'
        态=自身.存储.读快照()
        if 自身.绑定 is not 绑定 or 态.打开 is not True or 态.提交中 is True:
            return
        自身.存储.设(换字段(
            态,提交中=True,确认=None,已认=False,错误=None))
        try:
            绑定.规格.选定(选项.转字典(),绑定.上下文)
        except Exception as 错误:
            自身.依赖['ctx'].日志.警告(
                'ui-commands: 弹出选中回调失败 command='+str(绑定.命令),错误)
            if 自身.绑定 is not 绑定:
                return
            当前=自身.存储.读快照()
            自身.存储.设(换字段(当前,提交中=False,错误=str(错误)))
            return
        if 自身.绑定 is not 绑定:
            return
        自身.依赖['consume'](绑定.片段)
        自身.绑定=None
        自身.存储.关()
        自身.依赖['focusComposer']()

    def dismiss(自身,归还焦点:bool=False):
        '关掉壳。Escape 与菜单外点击可以把焦点还给编写器'
        if 自身.绑定 is None:
            return
        自身.绑定=None
        自身.存储.关()
        if 归还焦点:
            自身.依赖['focusComposer']()

    def dispose(自身):
        '会话拆除：清掉状态，不移动焦点'
        自身.绑定=None
        自身.存储.关()
