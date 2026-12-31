'会话检索用的活/已持久逻辑语料解析'
from __future__ import annotations
lazy from typing import TYPE_CHECKING as 仅类型检查
lazy from collections.abc import Callable as 可调用
lazy import threading#并发持久检查工作线程
lazy from dataclasses import dataclass as 数据类
lazy from ....模型后端.llm import 调用配置工具#拆离克隆
lazy from ....会话.会话持久化 import 会话持久化损坏错误#持久化损坏
lazy from ..异常 import 会话持久化失败,会话已损坏,会话不存在
lazy from .来源 import 会话头检查#头兼容断言
lazy from .冷读 import 冷读工具,逻辑源#句柄冷读 + 中断闭合
if 仅类型检查:
    from ....依赖.cordis import 上下文
    from ....内核.会话 import 会话


################################ 语料记录 ################################
@数据类(frozen=True)
class 语料记录:
    '一条逻辑语料。格式状态可以显式为 null，缺键时不写回字典'
    会话头:dict
    是否活会话:bool
    已持久:bool
    格式状态:object=None
    带格式状态:bool=False

    def 转字典(自身)->dict:
        '交给别的包时按原键组回'
        结果={'header':自身.会话头,'live':自身.是否活会话,'persisted':自身.已持久}
        if 自身.带格式状态:#快照里写了这个键，包括 null
            结果['formatStatus']=自身.格式状态
        return 结果

    def 排序键(自身)->tuple:
        '最新优先，其次按 id'
        会话头=自身.会话头
        return (-会话头['createdAt'],会话头['id'])

    def 克隆(自身)->语料记录:
        '换一份脱离的会话头，其余字段照抄。谱系追踪只带三样，格式状态不进结果'
        return 语料记录(调用配置工具.结构化克隆(自身.会话头),自身.是否活会话,自身.已持久)

    def 父会话号(自身)->object:
        '记录头里的父会话 id；无父为 None'
        会话头=自身.会话头
        return 会话头['parentSession'] if 'parentSession' in 会话头 else None


################################ 投影结果 ################################
class 投影结果:
    '一条投影的兑现或拒绝。消费方按变体分型，不按状态字符串分支'


@数据类(frozen=True)
class 投影兑现(投影结果):
    '投影成功。投影值自己是包装对象，由调用方组字典'
    会话号:str
    投影值:object

    def 转字典(自身)->dict:
        '交给别的包时按原键组回'
        return {'sessionId':自身.会话号,'status':'fulfilled','value':自身.投影值.转字典()}


@数据类(frozen=True)
class 投影拒绝(投影结果):
    '投影失败。原因原样保留给调用方，不在这里消毒'
    会话号:str
    原因:object

    def 转字典(自身)->dict:
        '交给别的包时按原键组回'
        return {'sessionId':自身.会话号,'status':'rejected','reason':自身.原因}


################################ 语料库 ################################
class 会话语料库:
    '按此刻挂上的持久化服务解析优先活会话的语料'

    def __init__(自身,上下文:上下文,持久检查并发:int):
        '可选依赖 sessionPersistence，并记下持久检查并发'
        自身._上下文=上下文
        自身._持久化=None
        自身._持久检查并发=持久检查并发
        def 持久化安装(子上下文:上下文)->可调用:
            '记下当前持久化服务并在拆除时清绑定'
            服务=子上下文.sessionPersistence
            自身._持久化=服务
            def 摘掉():
                '过期 disposer 不能清掉替换绑定'
                if 自身._持久化 is 服务:
                    自身._持久化=None
            return 摘掉
        纤程=上下文.依赖启动(['sessionPersistence'],持久化安装)
        def 创建拆除()->可调用:
            '返回拆除可选持久化 fiber 的清理器'
            def 拆除纤程():
                纤程.拆除()
            return 拆除纤程
        上下文.副作用(创建拆除,'sessionQuery.optionalPersistence')

    def 列出会话(自身,信号:object=None)->list:
        '列出完整逻辑语料，活会话优先，头已克隆'
        持久化=自身._持久化
        持久头列表=[] if 持久化 is None else 自身._列出持久(持久化,信号)
        记录表={}
        for 快照 in 持久头列表:
            会话头=快照['header']
            # 键在才写入，null 也保留；没有这个键就不出现在结果里
            if 'formatStatus' in 快照:
                记录=语料记录(调用配置工具.结构化克隆(会话头),False,True,快照['formatStatus'],True)
            else:
                记录=语料记录(调用配置工具.结构化克隆(会话头),False,True)
            记录表[会话头['id']]=记录
        for 会话 in 自身._上下文.sessions.列出():
            标识=会话.header['id']
            耐久=记录表[标识] if 标识 in 记录表 else None
            if 耐久 is not None:
                会话头检查.兼容(会话.header,耐久.会话头)
            记录表[标识]=语料记录(调用配置工具.结构化克隆(会话.header),True,耐久 is not None,'current',True)
        return sorted(记录表.values(),key=语料记录.排序键)

    def 加载(自身,会话号:str,信号:object=None)->逻辑源:
        '加载一条逻辑源，优先脱离的活快照'
        活=自身._上下文.sessions.获取(会话号)
        if 活 is not None:
            return 自身._拍活快照(活)
        持久化=自身._持久化
        if 持久化 is None:
            raise 会话语料库.未找到(会话号)
        持久头列表=自身._列出持久(持久化,信号)
        列出快照=None
        for 快照 in 持久头列表:
            if 快照['header']['id']==会话号:
                列出快照=快照
                break
        if 列出快照 is None:
            raise 会话语料库.未找到(会话号)
        加载结果=自身._检查持久(持久化,会话号,信号)
        # 冷读期间若被挂成活会话，改交活快照
        挂上=自身._上下文.sessions.获取(会话号)
        if 挂上 is not None:
            return 自身._拍活快照(挂上)
        会话头检查.兼容(加载结果.会话头,列出快照['header'])
        return 逻辑源(
            调用配置工具.结构化克隆(加载结果.会话头),
            加载结果.继承事件数,
            加载结果.事件,
        )

    def 批量投影(自身,会话号列表:list,投影器:可调用,信号:object=None)->list:
        '从一次持久列出立刻投影去重后的逻辑源'
        标识列表=list(dict.fromkeys(会话号列表))
        # 先投影活会话；剩下的一次列出，列出失败则整批拒绝
        解析表={}
        未解析=[]
        for 标识 in 标识列表:
            会话=自身._上下文.sessions.获取(标识)
            if 会话 is None:
                未解析.append(标识)
            else:
                解析表[标识]=会话语料库._投影源(标识,会话语料库._源活(会话),投影器)
        if len(未解析)==0:
            return [解析表[标识] for 标识 in 标识列表]
        持久化=自身._持久化
        if 持久化 is None:
            for 标识 in 未解析:
                解析表[标识]=投影拒绝(标识,会话语料库.未找到(标识))
            return [解析表[标识] for 标识 in 标识列表]
        try:
            持久头列表=自身._列出持久(持久化,信号)
        except Exception as 错误:
            for 标识 in 未解析:
                解析表[标识]=投影拒绝(标识,错误)
            return [解析表[标识] for 标识 in 标识列表]
        持久索引={快照['header']['id']:快照 for 快照 in 持久头列表}
        锁=threading.Lock()
        def 解析持久(标识:str):
            '解析一条持久会话并投影'
            if 标识 not in 持久索引:
                挂上=自身._上下文.sessions.获取(标识)
                结果=会话语料库._投影源(标识,会话语料库._源活(挂上),投影器) if 挂上 is not None else 投影拒绝(标识,会话语料库.未找到(标识))
                with 锁:
                    解析表[标识]=结果
                return
            列出快照=持久索引[标识]
            try:
                加载结果=自身._检查持久(持久化,标识,信号)
                # 冷读期间挂上的改用活源；这一条失败只拒绝自己
                挂上=自身._上下文.sessions.获取(标识)
                if 挂上 is not None:
                    结果=会话语料库._投影源(标识,会话语料库._源活(挂上),投影器)
                else:
                    会话头检查.兼容(加载结果.会话头,列出快照['header'])
                    结果=会话语料库._投影源(标识,加载结果,投影器)
                with 锁:
                    解析表[标识]=结果
            except Exception as 错误:
                with 锁:
                    解析表[标识]=投影拒绝(标识,错误)
        下标=0
        def 工作线程体():
            '领任务直到没有更多'
            nonlocal 下标
            while True:
                with 锁:
                    if 下标>=len(未解析):
                        return
                    标识=未解析[下标]
                    下标+=1
                解析持久(标识)
        工作线程数=min(自身._持久检查并发,len(未解析))
        if 工作线程数>0:
            线程表=[threading.Thread(target=工作线程体) for 线程序号 in range(工作线程数)]
            for 线程 in 线程表:
                线程.start()
            for 线程 in 线程表:
                线程.join()
        return [解析表[标识] for 标识 in 标识列表]

    @staticmethod
    def _投影源(会话号:str,源:逻辑源,投影器:可调用)->投影结果:
        '同步投影一条借用源'
        try:
            return 投影兑现(会话号,投影器(源))
        except Exception as 原因:
            # 投影器抛错收成 rejected，不让这一条打断整批
            return 投影拒绝(会话号,原因)

    @staticmethod
    def _源活(会话:会话)->逻辑源:
        '直接借用活对象的头、继承切口与事件'
        return 逻辑源(会话.header,会话.inheritedEventCount,tuple(会话.events))

    @staticmethod
    def _列出持久(持久化:object,信号:object)->list:
        '列出持久会话头；后端失败映射成持久化失败'
        try:
            选项=None if 信号 is None else {'signal':信号}
            return 持久化.列出(选项)
        except Exception as 错误:
            raise 会话持久化失败('会话持久化列表失败：'+会话语料库.错误消息(错误),原因=错误)

    @staticmethod
    def _检查持久(持久化:object,会话号:str,信号:object)->逻辑源:
        '冷读一条持久会话（已存 + 中断末回合内存闭合），映射查询错误'
        try:
            return 冷读工具.读取(持久化,会话号,信号)
        except Exception as 错误:
            # 存储损坏单独成一类，其余冷读失败都记成持久化失败
            if isinstance(错误,会话持久化损坏错误):
                raise 会话已损坏('已存储的会话「'+str(会话号)+'」已损坏：'+会话语料库.错误消息(错误),原因=错误)
            raise 会话持久化失败('读取已存储的会话「'+str(会话号)+'」失败：'+会话语料库.错误消息(错误),原因=错误)

    @staticmethod
    def _拍活快照(会话:会话)->逻辑源:
        '克隆活会话的头、继承切口与事件'
        return 逻辑源(
            调用配置工具.结构化克隆(会话.header),
            会话.inheritedEventCount,
            tuple(会话.events),
        )

    @staticmethod
    def 未找到(会话号:str)->会话不存在:
        '包装会话未找到错误'
        return 会话不存在('未找到会话「'+str(会话号)+'」')

    @staticmethod
    def 错误消息(错误:object)->str:
        '取出可打印错误消息'
        return str(错误) if isinstance(错误,BaseException) else '未知错误'
