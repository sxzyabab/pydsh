'每个会话一份模型目录。两条入口共用它'
from __future__ import annotations
lazy from dataclasses import replace as 替换字段
lazy from collections.abc import Callable as 可调用
lazy from typing import TYPE_CHECKING as 仅类型检查
if 仅类型检查:
    from ...依赖.cordis import 上下文
    from .服务 import 会话模型选择
    from .代际目录 import 代际目录
lazy from .异常 import 模型选择错误
lazy from .提供方顺序 import 提供方顺序工具
lazy from .规格 import (
    目录规格,
    选定成功,
    选定失败,
    选择规格,
)

__all__=['目录变了','模型目录存储','模型目录']


目录变了='model-selection/directory/changed'#模型目录存储每次写入后广播


class 模型目录存储:
    '一份会话模型目录的唯一所有者。每次写入后广播一次'

    def __init__(自身,上下文:上下文):
        '状态就长在存储上'
        自身.上下文=上下文
        自身.状态=目录规格()

    def 读快照(自身)->目录规格:
        '当前快照。两次变化之间是同一个对象'
        return 自身.状态

    def 设置快照(自身,快照:目录规格):
        '换一份快照并广播'
        自身.状态=快照
        自身.上下文.广播(目录变了)


class 模型目录:
    '共享 Host 目录和持久选定投影，经同一次选择提交'
    def __init__(自身,会话线:会话模型选择,可用:可调用,目录账本:代际目录,投影源:object):
        '订上目录和投影，并立刻按它们算一版快照'
        自身.会话线=会话线
        自身.可用=可用
        自身.目录账本=目录账本
        自身.投影源=投影源
        自身.存储=模型目录存储(会话线.上下文)
        自身.世代=0
        自身.已拆除=False
        def 目录已发布(*_忽略:object):
            '共享目录换了就重算这份快照'
            自身.同步输入()
        自身.卸目录=会话线.上下文.监听(
            'model-selection/catalog/changed',目录已发布)
        自身.卸投影=自身.投影源.订(自身.同步输入)
        自身.同步输入()

    def 加载(自身)->目录规格:
        '确保共享目录已加载，并交出重算后的快照'
        自身.断言可用()
        自身.目录账本.加载()
        自身.同步输入()
        return 自身.存储.读快照()

    def 提交选择(自身,选定:选择规格)->选定成功|选定失败:
        '提交完整选定。过期应答不再改存储，失败写在快照上也原样返回'
        自身.断言可用()
        自身.世代+=1
        本轮=自身.世代
        新态=替换字段(自身.存储.读快照(),
            状态='selecting',待定=选定,错误=None)
        自身.存储.设置快照(新态)
        try:
            自身.会话线.提交选择(选定)
            结果=选定成功()
        except Exception as 错误:
            if 'code' in 错误.__dict__ and 'message' in 错误.__dict__:
                结果=选定失败(码=str(错误.code),消息=str(错误.message))
            else:
                结果=选定失败(码=None,消息=str(错误))
        if 自身.已拆除 or 本轮!=自身.世代:
            return 结果
        if isinstance(结果,选定失败):
            文=str(结果.码)+': '+结果.消息
            新态=替换字段(自身.存储.读快照(),
                状态='error',待定=None,错误=文)
            自身.存储.设置快照(新态)
            return 结果
        新态=替换字段(自身.存储.读快照(),
            状态='ready',待定=None,错误=None)
        自身.存储.设置快照(新态)
        自身.同步输入()
        return 结果

    def 重置连接(自身):
        '作废上一代 Host 还在飞的选定，再按当前目录和投影重算'
        if 自身.已拆除:
            return
        自身.世代+=1
        现态=自身.存储.读快照()
        if 现态.状态=='selecting':
            现态=替换字段(现态,状态='idle')
        自身.存储.设置快照(替换字段(现态,待定=None,错误=None))
        自身.同步输入()

    def 拆除(自身):
        '会话拆掉之后，迟到的应答不能再写快照'
        自身.已拆除=True
        自身.卸投影()
        自身.卸目录()

    def 断言可用(自身):
        '子智能体会话不能走模型 RPC'
        if 自身.可用() is not True:
            模型选择错误.抛出子会话不可选()

    def 同步输入(自身):
        '按共享目录和持久投影重算这份快照'
        if 自身.已拆除:
            return
        目录态=自身.目录账本.存储.读快照()
        投影值=自身.投影源.取快照()
        投影下一=None
        if 投影值 is not None:
            下一原始=投影值['next']
            if 下一原始 is not None:
                投影下一=选择规格.从原始(下一原始)
        名录=目录态.名录
        打算=None
        if 投影下一 is not None:
            打算=投影下一
        elif 名录 is not None:
            打算=名录.默认选择
        推理=None if 打算 is None else 自身.目录账本.查推理(打算)
        力度=None
        if 打算 is not None and 打算.力度 is not None:
            力度=打算.力度
        elif 推理 is not None:
            力度=推理.默认力度
        留下力度=None
        if 力度 is not None:
            留下力度=力度
            if 推理 is not None:
                力度名=推理.查力度名称(力度)
                if 力度名 is not None:
                    留下力度=力度名
        分组列=()
        if 名录 is not None:
            分组列=提供方顺序工具.排列模型提供方(名录.分组)
        失败列=() if 名录 is None else 名录.失败
        现态=自身.存储.读快照()
        if 目录态.状态!='ready' or 名录 is None:
            新态=替换字段(现态,
                当前=None if 名录 is None else 现态.当前,
                分组=分组列,
                失败=失败列,
                状态='error' if 目录态.状态=='error' else 'loading',
                待定=现态.待定,
                错误=目录态.错误,
                保留力度=留下力度,
            )
            自身.存储.设置快照(新态)
            return
        选定=投影下一 if 投影下一 is not None else 名录.默认选择
        新态=替换字段(现态,
            当前=选定,
            分组=分组列,
            失败=失败列,
            状态='selecting' if 现态.状态=='selecting' else 'ready',
            待定=现态.待定,
            错误=None,
            保留力度=留下力度,
        )
        自身.存储.设置快照(新态)
