'当前 Host 代际的一份模型目录，所有会话选择器共用'
from __future__ import annotations
lazy from dataclasses import dataclass as 数据类
lazy from typing import TYPE_CHECKING as 仅类型检查
lazy from .规格 import 模型名录,选择规格,推理规格
if 仅类型检查:
    from ...依赖.cordis import 上下文

__all__=['目录账本状态','代际目录存储','代际目录']


@数据类(frozen=True)
class 目录账本状态:
    '共享模型目录的一份快照'
    名录:模型名录|None=None
    状态:str='idle'
    错误:str|None=None


class 代际目录存储:
    '共享模型目录的唯一所有者。每次写入后广播一次'

    def __init__(自身,上下文:上下文):
        '从空闲开始'
        自身.上下文=上下文
        自身.状态=目录账本状态()

    def 读快照(自身)->目录账本状态:
        '当前快照。两次变化之间是同一个对象'
        return 自身.状态

    def 设置快照(自身,名录:模型名录|None,状态:str,错误:str|None):
        '换一份目录快照并广播'
        自身.状态=目录账本状态(名录=名录,状态=状态,错误=错误)
        自身.上下文.广播('model-selection/catalog/changed')


class 代际目录:
    '当前 Host 代际最多加载一份模型目录'
    def __init__(自身,上下文:上下文):
        '记下远程上下文、推理表和空闲快照'
        自身.上下文=上下文
        自身.存储=代际目录存储(上下文)
        自身.推理={}
        自身.世代=0
        自身.飞行=None

    @classmethod
    def 构建模型名录(类,上下文:上下文,默认选择:object=None)->dict:
        '把内核 LLM 注册表投影成界面读的模型名录字典。供其他包消费的边界出口'
        return 模型名录.从上下文(上下文,默认选择).转字典()

    def 查推理(自身,选定:选择规格)->推理规格|None:
        '读这一代见过的推理元数据。模型已经离开目录也还留着'
        return 自身.推理.get(选定.路由键())

    def 加载(自身)->模型名录|None:
        '返回当前代际的目录。已经在飞的那一次不再另打远程'
        态=自身.存储.读快照()
        if 态.状态=='ready' and 态.名录 is not None:
            return 态.名录
        if 自身.飞行 is not None:
            return 态.名录
        世代=自身.世代
        操作=object()
        自身.飞行=操作
        自身.存储.设置快照(态.名录,'loading',None)
        try:
            名录=模型名录.从上下文(自身.上下文)
            if 世代==自身.世代:
                for 分组 in 名录.分组:
                    for 模型 in 分组.模型列:
                        自身.推理[(分组.标识,模型.标识)]=模型.推理
                自身.存储.设置快照(名录,'ready',None)
            return 名录
        except Exception as 错误:
            if 世代==自身.世代:
                自身.存储.设置快照(态.名录,'error',str(错误))
            raise
        finally:
            if 自身.飞行 is 操作:
                自身.飞行=None
                if 世代!=自身.世代:
                    try:
                        自身.加载()
                    except Exception as 错误:
                        自身.上下文.日志.警告(
                            'ui-model-selection: 模型目录重载失败',错误)

    def 失效(自身,清空:bool=False):
        '使已加载目录失效。正在加载的那一次结束时会按新世代再载'
        自身.世代+=1
        if 自身.飞行 is not None:
            return
        态=自身.存储.读快照()
        名录=None if 清空 else 态.名录
        自身.存储.设置快照(名录,'idle',None)

    def 刷新(自身):
        'Host 侧模型输入变了就失效并重载。失败留在目录快照上'
        自身.失效()
        try:
            自身.加载()
        except Exception:
            #失败已写进目录快照，这里不再向上抛
            return

    def 重置世代(自身):
        '清掉上一代 Host 的值，再加载这一代'
        自身.推理.clear()
        自身.失效(True)
        try:
            自身.加载()
        except Exception:
            #失败已写进目录快照，这里不再向上抛
            return
