'''按运行时的父链解析 Team 根与成员名。

成员名与路径解析只读各父会话拥有的子智能体目录，从不激活智能体'''
from __future__ import annotations
lazy from typing import TYPE_CHECKING as 仅类型检查
lazy from dataclasses import dataclass as 数据类
lazy from ....子智能体.子智能体 import 名录状态工具,名录条目
lazy from ..异常 import 团队根不可达,团队目标不存在,团队依赖缺席
if 仅类型检查:
    from ....依赖.cordis import 上下文

__all__=['谱系工具','解析成员']

根名字='lead'#模型看到的根名

@数据类(frozen=True)
class 成员指向:
    '从根解析出的成员。标识是会话 id，名字是从根起的路径或根名'
    标识:str
    名字:str


class 谱系工具:
    '按运行时的父链解析 Team 根、成员名与直接子目录'

    @staticmethod
    def 根智能体(上下文:上下文,智能体:object)->object:
        '按已登记的父链解析精确在线智能体的 Team 根。origin 不是 subagent 时自己就是根；创建者已下线则拒绝'
        if 上下文.agents.获取(智能体.id) is not 智能体:
            raise 团队根不可达('访问子智能体树需要精确的在线调用方')
        当前=智能体
        见过={智能体.id}
        while True:
            头=当前.session.header
            父标识=头.get('parentSession')
            if 头.get('origin')!='subagent' or 父标识 is None:
                return 当前
            #父链重复出现就是环
            if 父标识 in 见过:
                raise 团队根不可达('子智能体的创建祖先链成环')
            见过.add(父标识)
            父=上下文.agents.获取(父标识)
            if 父 is None:
                raise 团队根不可达('智能体没有活跃的运行时所有者')
            当前=父

    @staticmethod
    def 成员名(上下文:上下文,智能体:object)->str:
        '一个在线成员从根起的完整名字；某层目录没有名字时退回到它的会话身份'
        分段=[]
        当前=智能体
        while 当前.session.header.get('origin')=='subagent':
            父=None
            父标识=当前.session.header.get('parentSession')
            if 父标识 is not None:
                父=上下文.agents.获取(父标识)
            if 父 is None:
                return 智能体.id
            段=None
            for 条目 in 谱系工具.读目录(上下文,父.session.id):
                if 条目.标识==当前.id:
                    段=条目.名字
                    break
            if 段 is None:
                return 智能体.id
            分段.append(段)
            当前=父
        if len(分段)==0:
            return 根名字
        #段从叶往根收集，拼路径前倒过来
        分段.reverse()
        return '/'.join(分段)

    @staticmethod
    def 读目录(上下文:上下文,会话标识:str)->tuple:
        '''读一个父会话拥有的直接子目录行。

        在线会话直接读投影状态；已下线的会话读持久日志的线视图，两者都不激活智能体'''
        在线=上下文.sessions.获取(会话标识)
        if 在线 is not None:
            状态=上下文.sessionProjections.状态(在线,'subagentCatalog')
            return () if 状态 is None else 名录状态工具.名录条目于状态(状态)
        查询=上下文.获取服务('sessionQuery',False)
        if 查询 is None:
            raise 团队依赖缺席('解析离线会话的队友名需要 sessionQuery 服务')
        观察=查询.observeSession(会话标识,{})
        try:
            投影=观察.投影
            值=投影['values'] if isinstance(投影,dict) and 'values' in 投影 else 投影
            if not isinstance(值,dict) or 'subagentCatalog' not in 值:
                return ()
            行表=[]
            for 行 in 值['subagentCatalog']:
                行表.append(名录条目.从原始(行))
            return tuple(行表)
        finally:
            观察.关闭()


def 解析成员(上下文:上下文,领队:object,目标:str)->成员指向:
    '把面向模型的所有者目标解析成成员指向。目标可以是根名、从根起的路径或在线会话 id；按路径读目录，不启动已下线成员'
    if 目标==根名字:
        return 成员指向(领队.id,根名字)
    在线=上下文.agents.获取(目标)
    if 在线 is not None and 谱系工具.根智能体(上下文,在线) is 领队:
        return 成员指向(在线.id,谱系工具.成员名(上下文,在线))
    当前标识=领队.id
    见过={领队.id}
    for 段 in 目标.split('/'):
        命中=None
        for 条目 in 谱系工具.读目录(上下文,当前标识):
            if 条目.名字==段 and 条目.模式=='continuable':
                命中=条目
                break
        if 命中 is None or 命中.标识 in 见过:
            raise 团队目标不存在(f'找不到可续跑的队友 {目标!r}')
        见过.add(命中.标识)
        当前标识=命中.标识
    return 成员指向(当前标识,目标)
