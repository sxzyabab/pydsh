from __future__ import annotations
lazy from collections.abc import Callable as 可调用
lazy from typing import TYPE_CHECKING as 仅类型检查
lazy from .异常 import 命令错误
lazy import threading
lazy from .解析 import 第一方定义,拼写别名
if 仅类型检查:
    from ...交互.命令 import 命令描述记录

__all__=['命令目录']

class 目录格子:
    '一场会话的目录缓存格'
    def __init__(自身):
        '从未拉过'
        自身.状态='cold'
        自身.命令表=()
        自身.代次=0
        自身.最近错误=None
        自身.等待者=[]

class 命令目录:
    '按会话缓存宿主命令目录。事件和远程调用由拥有它的服务来接'
    def __init__(自身,拉命令:可调用):
        '记下按会话拉目录的回调'
        自身.拉命令=拉命令
        自身.格子表={}

    def 取状态(自身,会话标识:str)->str:
        '这场会话现在的缓存状态。没碰过是 cold'
        if 会话标识 not in 自身.格子表:
            return 'cold'
        return 自身.格子表[会话标识].状态

    def 解析(自身,会话标识:str,名:str)->命令描述记录|None:
        '在就绪目录上同步查找。精确名优先，再按中英文令牌别名'
        if 会话标识 not in 自身.格子表:
            return None
        格子=自身.格子表[会话标识]
        if 格子.状态!='ready':
            return None
        for 描述符 in 格子.命令表:
            if 描述符.名称==名:
                return 描述符
        if 名 not in 拼写别名:
            return None
        方名=拼写别名[名]
        包名=第一方定义[方名]
        for 描述符 in 格子.命令表:
            if 描述符.定义标识==包名:
                return 描述符
        return None

    def 全部失效(自身):
        '软失效：每个已经碰过的会话再拉一次，就绪快照在新结果到来前继续可用'
        for 键 in list(自身.格子表.keys()):
            自身.刷新(键)

    def 重置会话(自身,会话标识:str):
        '丢掉这场会话的旧组合，再预热新目录'
        格子=自身.取格子(会话标识)
        格子.状态='cold'
        格子.命令表=()
        格子.最近错误=None
        自身.刷新(会话标识)

    def 重置已连接(自身):
        '重连后丢掉每个快照并预热'
        for 键,格子 in list(自身.格子表.items()):
            格子.状态='cold'
            格子.命令表=()
            自身.刷新(键)

    def 预热(自身,会话标识:str):
        '冷的或失败的会话点火拉一次'
        格子=自身.取格子(会话标识)
        if 格子.状态=='cold' or 格子.状态=='failed':
            自身.刷新(会话标识)

    def 刷新(自身,会话标识:str):
        '拉一次。只有仍是这场会话最新的那次才能写下 ready 或 failed'
        格子=自身.取格子(会话标识)
        格子.代次+=1
        本代=格子.代次
        if 格子.状态!='ready':
            格子.状态='pending'
        try:
            命令表=自身.拉命令(会话标识)
            if 本代!=格子.代次:
                return
            格子.命令表=tuple(命令表)
            格子.状态='ready'
            格子.最近错误=None
        except Exception as 错误:
            if 本代!=格子.代次:
                return
            格子.命令表=()
            格子.状态='failed'
            格子.最近错误=错误
        finally:
            if 本代==格子.代次:
                醒来=格子.等待者
                格子.等待者=[]
                for 唤醒 in 醒来:
                    唤醒()

    def 确保就绪(自身,会话标识:str,信号:object)->tuple:
        '等到目录能用。失败则抛出'
        格子=自身.取格子(会话标识)
        while True:
            if 格子.状态=='ready':
                return 格子.命令表
            if 格子.状态!='pending':
                自身.刷新(会话标识)
                if 格子.状态=='ready':
                    return 格子.命令表
                if 格子.状态=='failed':
                    raise 命令错误('command directory warmup failed: '+str(格子.最近错误))
                continue
            门=threading.Event()
            def 完成(本门:object=门):
                '这次拉取已经发布'
                本门.set()
            格子.等待者.append(完成)
            if 格子.状态!='pending' and 完成 in 格子.等待者:
                格子.等待者=[项 for 项 in 格子.等待者 if 项 is not 完成]
                完成()
            门.wait()
            if 格子.状态=='failed':
                raise 命令错误('command directory warmup failed: '+str(格子.最近错误))

    def 取格子(自身,会话标识:str)->目录格子:
        '没有格子就建一格'
        if 会话标识 not in 自身.格子表:
            自身.格子表[会话标识]=目录格子()
        return 自身.格子表[会话标识]
