from __future__ import annotations
lazy from collections.abc import Callable as 可调用
lazy from typing import TYPE_CHECKING as 仅类型检查
lazy import threading
lazy from dataclasses import dataclass as 数据类
lazy from ...依赖.工具 import 聚合错误

__all__=['浏览器操作运行时错误','会话资源','会话资源选项','会话资源条目']

lazy from .异常 import 浏览器操作运行时错误
if 仅类型检查:
    from ...依赖.cordis import 上下文

@数据类(frozen=True)
class 会话资源选项:
    '惰性浏览器资源的标签、是否独占，以及打开函数'
    标签:str
    独占:bool
    打开:object

class 会话资源条目:
    '一个智能体上已经打开的浏览器资源'
    def __init__(自身,资源:dict):
        '资源是 open 交回的含 value 与 close 的 dict'
        自身.资源=资源
        自身.锁=threading.RLock()
        自身.已关=False
        自身.关错误=None

class 会话资源:
    '按活智能体惰性获取资源，并串行其操作'
    def __init__(自身,上下文:上下文,选项:会话资源选项):
        '选项是 会话资源选项。open 返回含 value 与 close 的 dict，失败则抛出'
        自身.上下文=上下文
        自身.选项=选项
        自身.条目={}
        自身.所有者拆除={}
        自身.拆过的所有者=set()
        自身.拆除完成=None
        自身.拆除错误=None

    def 可用(自身,智能体:object)->bool:
        '该所有者能否使用或获取浏览器'
        if 自身.拆除完成 is not None:
            return False
        if 智能体 in 自身.拆过的所有者:
            return False
        if 'agents' not in 自身.上下文:
            return False
        登记=自身.上下文['agents']
        if 登记.get(智能体.id) is not 智能体:
            return False
        if 智能体 in 自身.条目:
            return True
        if 自身.选项.独占 and len(自身.条目)>0:
            return False
        return True

    def 获取句柄(自身,智能体:object,信号:object=None)->object:
        '没有则获取一次，返回资源句柄'
        条目=自身.条目于(智能体)
        return 条目.资源['value']

    def 运行(自身,智能体:object,操作:可调用)->object:
        '等本 Session 先前操作结束后执行。操作失败则抛出，成功返回操作结果'
        条目=自身.条目于(智能体)
        with 条目.锁:
            return 操作(条目.资源['value'])

    def 拆除(自身):
        '失败的 close 保留错误并抛出。后到的调用等同一轮拆除'
        if 自身.拆除完成 is not None:
            自身.拆除完成.wait()
            if 自身.拆除错误 is not None:
                raise 自身.拆除错误
            return
        完成=threading.Event()
        自身.拆除完成=完成
        错误表=[]
        try:
            for 智能体,条目 in list(自身.条目.items()):
                try:
                    自身.关条目(智能体,条目)
                except Exception as 错误:
                    错误表.append(错误)
            if len(错误表)>0:
                raise 聚合错误(错误表,自身.选项.标签+': 浏览器清理失败')
            for 所有者拆除 in list(自身.所有者拆除.values()):
                所有者拆除()
        except Exception as 错误:
            自身.拆除错误=错误
            完成.set()#叫醒后到的拆除
            raise
        完成.set()

    def 条目于(自身,智能体:object)->会话资源条目:
        '准入失败则同步抛出本包异常'
        登记=自身.上下文.get('agents')
        if 自身.拆除完成 is not None or 智能体 in 自身.拆过的所有者 or 登记 is None or 登记.get(智能体.id) is not 智能体:
            raise 浏览器操作运行时错误(自身.选项.标签+': Session 不是存活的浏览器所有者')
        if 智能体 in 自身.条目:
            return 自身.条目[智能体]
        if 自身.选项.独占 and len(自身.条目)>0:
            raise 浏览器操作运行时错误(自身.选项.标签+': 附着的浏览器已被另一个 Session 占用')
        if 智能体 not in 自身.所有者拆除:
            def 拆除条目():
                '关本智能体的条目并摘掉自己'
                自身.拆过的所有者.add(智能体)
                if 智能体 in 自身.条目:
                    自身.关条目(智能体,自身.条目[智能体])
                if 智能体 in 自身.所有者拆除:
                    del 自身.所有者拆除[智能体]
            def 会话拆除()->可调用:
                '登记智能体作用域的拆除器：关本条'
                return 拆除条目
            自身.所有者拆除[智能体]=智能体.ctx.副作用(会话拆除,自身.选项.标签+'.session')
        try:
            资源=自身.选项.打开(智能体,None)
        except Exception:#open 已自行回滚
            自身.条目.pop(智能体,None)
            raise
        条目=会话资源条目(资源)
        自身.条目[智能体]=条目
        return 条目

    def 关条目(自身,智能体:object,条目:会话资源条目):
        '同一条只关一次。关闭失败仍等本条目的操作结束'
        if 条目.已关:
            if 条目.关错误 is not None:
                raise 条目.关错误
            return
        条目.已关=True
        with 条目.锁:
            try:
                资源=条目.资源
                if 资源 is not None:
                    资源['close']()
                自身.条目.pop(智能体,None)
            except Exception as 错误:
                条目.关错误=错误
                raise
