'按所有者记下文件在或不在。写和编辑按这次记录决定能不能动'
from __future__ import annotations
lazy from typing import TYPE_CHECKING as 仅类型检查
lazy from collections.abc import Callable as 可调用
lazy from dataclasses import dataclass
lazy from ..文件系统 import (
    尚未观察,路径不存在,仅新建意图,按版本替换意图,编辑守卫,
    存在观察载荷,缺失观察载荷,
)
if 仅类型检查:
    from ...依赖.cordis import 上下文
    from ...内核.工具 import 工具执行
    from ..文件系统 import 文件系统目标

__all__=['存在观察','缺失观察','观察态门','文件系统观察策略插件']

@dataclass(frozen=True)
class 存在观察:
    '这个目标当时在，版本是看到的那一版'
    版本:object

@dataclass(frozen=True)
class 缺失观察:
    '这个目标当时不在'

class 观察所有者工具:
    '从工具执行取出观察所有者的会话标识'

    @staticmethod
    def 取所有者(行动者:工具执行|None)->object:
        '从工具执行取会话标识，拿不到给 None'
        if 行动者 is None:
            return None
        智能体=行动者.智能体
        if 智能体 is None:
            return None
        会话=智能体.session
        if 会话 is None:
            return None
        return 会话.id

class 观察态门:
    '一个上下文里的观察，按所有者记下目标在或不在。'
    def __init__(自身):
        '所有者标识到目标键到观察。会话拆除时清掉对应条目'
        自身.观察簿={}

    def _先前(自身,目标:文件系统目标,行动者:工具执行|None)->存在观察|缺失观察|None:
        '取这个所有者在这个目标上记下的上一次观察；没有给 None'
        所有者标识=观察所有者工具.取所有者(行动者)
        if 所有者标识 is None:
            return None
        if 所有者标识 not in 自身.观察簿:
            return None
        目标表=自身.观察簿[所有者标识]
        if 目标.目标键 not in 目标表:
            return None
        return 目标表[目标.目标键]

    def 写意图(自身,目标:文件系统目标,行动者:工具执行|None)->仅新建意图|按版本替换意图:
        '见过且当时在：按那个版本替换。没见过或当时不在：只允许新建'
        先前=自身._先前(目标,行动者)
        if isinstance(先前,存在观察):
            return 按版本替换意图(先前.版本)
        return 仅新建意图()

    def 编辑意图(自身,目标:文件系统目标,行动者:工具执行|None)->编辑守卫:
        '没见过拒绝。当时不在拒绝。当时在则用那个版本做比较'
        展示路径=目标.展示路径
        先前=自身._先前(目标,行动者)
        if 先前 is None:
            raise 尚未观察(f'编辑「{展示路径}」之前必须先读取')
        if isinstance(先前,缺失观察):
            raise 路径不存在(f'不能编辑「{展示路径}」：文件不存在')
        return 编辑守卫(先前.版本)

    def 观察(自身,目标:文件系统目标,观察载荷:存在观察载荷|缺失观察载荷,行动者:工具执行|None):
        '有所有者时记下这一次在或不在'
        所有者标识=观察所有者工具.取所有者(行动者)
        if 所有者标识 is None:
            return
        if type(观察载荷) is 存在观察载荷:
            记录=存在观察(观察载荷.版本)
        else:
            记录=缺失观察()
        if 所有者标识 not in 自身.观察簿:
            自身.观察簿[所有者标识]={}
        自身.观察簿[所有者标识][目标.目标键]=记录

class 文件系统观察策略插件:
    '挂上三个 fs 意图事件；拆掉时丢掉全部观察。'
    依赖=[]

    def __init__(自身,上下文:上下文):
        自身.上下文=上下文

    def 初始化(自身):
        上下文=自身.上下文
        观察门=观察态门()
        def 拆除工厂()->可调用:
            '拆掉时清空观察簿'
            def 清理():
                观察门.观察簿.clear()
            return 清理
        上下文.副作用(拆除工厂,'fs-observation-policy observed-state teardown')
        def 写意图监听(目标:文件系统目标,行动者:工具执行|None,*其余:object)->仅新建意图|按版本替换意图:
            '占用写意图这一槽，不把决策交给下一个监听器'
            return 观察门.写意图(目标,行动者)
        上下文.监听('fs/write-intent',写意图监听)
        def 编辑意图监听(目标:文件系统目标,行动者:工具执行|None,*其余:object)->编辑守卫:
            '占用编辑意图这一槽'
            return 观察门.编辑意图(目标,行动者)
        上下文.监听('fs/edit-intent',编辑意图监听)
        def 观察监听(目标:文件系统目标,观察载荷:存在观察载荷|缺失观察载荷,行动者:工具执行|None,*其余:object):
            '同步记下观察。成功的变更已经提交，这里不再抛错'
            观察门.观察(目标,观察载荷,行动者)
        上下文.监听('fs/observed',观察监听)
        def 会话拆除(派发对象:object,会话:object):
            '会话拆除后丢掉它的观察'
            观察门.观察簿.pop(会话.id,None)
        上下文.监听('session/disposed',会话拆除)

default=文件系统观察策略插件
