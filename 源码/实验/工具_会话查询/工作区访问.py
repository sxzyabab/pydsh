'调用方身份、工作区授权，以及可见谱系投影'
from __future__ import annotations
lazy from typing import TYPE_CHECKING as 仅类型检查
lazy from ...会话检索.会话查询 import 投影拒绝
if 仅类型检查:
    from ...依赖.cordis import 上下文
lazy from .服务边界 import 查询服务边界工具,工具会话查询错误,会话查询工具未授权

class 工作区访问工具:
    '会话查询的调用方身份与工作区授权'
    @staticmethod
    def 调用方(执行上下文:object)->dict:
        '从工具执行取出调用方'
        智能体=执行上下文.智能体
        if 智能体 is None:
            raise 工具会话查询错误(
                'session query tools require an agent-bound caller',
                'SESSION_QUERY_TOOL_MISSING_AGENT',
            )
        return {'id':智能体.session.id,'header':智能体.session.header,'events':智能体.session.events}

    @staticmethod
    def 目标号(参数:dict,调用方:dict)->object:
        '解析目标会话 id；缺省为调用方自己'
        if 'session_id' in 参数 and 参数['session_id'] is not None:
            return 参数['session_id']
        return 调用方['id']

    @staticmethod
    def 授权目标(上下文:上下文,调用方:dict,目标:object,信号:object):
        '授权单个目标；未授权则抛'
        if 目标==调用方['id']:
            return
        工作目录=工作区访问工具.工作区目录(调用方['header'])
        if 工作目录 is None:
            raise 查询服务边界工具.未授权目标()
        def 执行过滤():
            '按 id 加 cwd 过滤'
            return 上下文.sessionQuery.过滤会话([
                {'kind':'id','values':[目标]},{'kind':'cwd','values':[工作目录]},
            ],信号)
        记录列表=查询服务边界工具.调用(上下文,信号,'target authorization',执行过滤)
        if len(记录列表)!=1:
            raise 查询服务边界工具.未授权目标()

    @staticmethod
    def 工作区目录(会话头:dict)->object:
        '会话头的工作区目录；缺席即 None'
        return 会话头['cwd'] if 'cwd' in 会话头 else None

    @staticmethod
    def 记录已授权(记录:object,调用方:dict)->bool:
        '记录是否可见'
        return 工作区访问工具.头已授权(记录.会话头,调用方)

    @staticmethod
    def 头已授权(会话头:dict,调用方:dict)->bool:
        '头是否对调用方可见'
        调用目录=工作区访问工具.工作区目录(调用方['header'])
        会话目录=工作区访问工具.工作区目录(会话头)
        if 会话头['id']==调用方['id']:
            return 会话目录==调用目录#自己总可见，只要求目录一致
        #别的会话必须落在同一个确实存在的工作区里
        return 调用目录 is not None and 会话目录==调用目录

    @staticmethod
    def 校验观察目标已授权(调用方:dict,目标:object,观察头:dict):
        '断言观察头属于已授权目标'
        if 观察头['id']!=目标 or not 工作区访问工具.头已授权(观察头,调用方):
            raise 查询服务边界工具.未授权目标()

    @staticmethod
    def 授权会话号列表(上下文:上下文,调用方:dict,会话号列表:list,信号:object)->set:
        '批量授权会话 id'
        唯一=list(dict.fromkeys(会话号列表))
        授权结果=set()
        if 调用方['id'] in 唯一:
            授权结果.add(调用方['id'])
        工作目录=工作区访问工具.工作区目录(调用方['header'])
        其他=[标识 for 标识 in 唯一 if 标识!=调用方['id']]
        if 工作目录 is None or len(其他)==0:
            return 授权结果
        def 执行过滤():
            '按 id 加 cwd 过滤'
            return 上下文.sessionQuery.过滤会话([
                {'kind':'id','values':其他},{'kind':'cwd','values':[工作目录]},
            ],信号)
        记录列表=查询服务边界工具.调用(上下文,信号,'session-id authorization',执行过滤)
        请求集=set(其他)
        for 记录 in 记录列表:
            标识=记录.会话头['id']
            if 标识 in 请求集 and 工作区访问工具.记录已授权(记录,调用方):
                授权结果.add(标识)
        return 授权结果

    @staticmethod
    def 读取标题表(上下文:上下文,调用方:dict,会话号列表:list,信号:object)->dict:
        '批量读标题'
        结果={}
        def 执行观察():
            '读标题快照'
            return 上下文.sessionQuery.批量读取标题快照(会话号列表,信号)
        观察列表=查询服务边界工具.调用(上下文,信号,'title observation',执行观察)
        for 观察 in 观察列表:
            if isinstance(观察,投影拒绝):
                结果[观察.会话号]=工作区访问工具.不可用标题(上下文,观察.原因)
                continue
            观察值=观察.投影值
            工作区访问工具.校验观察目标已授权(调用方,观察.会话号,观察值.会话)
            标题=观察值.标题.标题 if 观察值.标题 is not None else None
            结果[观察.会话号]={'text':标题 if 标题 is not None else 'untitled'}
        return 结果

    @staticmethod
    def 读取标题(上下文:上下文,调用方:dict,标识:object,信号:object)->dict:
        '读单标题'
        return 工作区访问工具.读取标题表(上下文,调用方,[标识],信号)[标识]

    @staticmethod
    def 不可用标题(上下文:上下文,错误:object)->dict:
        '把失败收成不可用标题'
        消毒=查询服务边界工具.消毒错误(上下文,'title observation item',错误)
        if isinstance(消毒,会话查询工具未授权):
            raise 消毒
        return {'text':'untitled','unavailableCode':消毒.code}

    @staticmethod
    def 授权后代(节点列表:list,调用方:dict)->list:
        '投影可见后代树，洞为 None'
        结果=[]
        栈=[{'node':节点,'target':结果,'depth':0} for 节点 in reversed(节点列表)]
        while len(栈)>0:
            栈帧=栈.pop()
            节点=栈帧['node']
            if not 工作区访问工具.记录已授权(节点.会话,调用方):
                栈帧['target'].append(None)
                continue
            投影={'record':节点.会话,'descendants':[]}
            栈帧['target'].append(投影)
            for 子节点 in reversed(节点.后代):
                栈.append({'node':子节点,'target':投影['descendants'],'depth':栈帧['depth']+1})
        return 结果

    @staticmethod
    def 遍历后代(节点列表:list):
        '前序遍历后代树，带深度'
        栈=[{'node':节点,'depth':0} for 节点 in reversed(节点列表)]
        while len(栈)>0:
            当前=栈.pop()
            yield 当前
            if 当前['node'] is None:
                continue
            for 子节点 in reversed(当前['node']['descendants']):
                栈.append({'node':子节点,'depth':当前['depth']+1})

    @staticmethod
    def 后代号列表(节点列表:list)->list:
        '收集可见后代 id'
        标识列表=[]
        for 后代项 in 工作区访问工具.遍历后代(节点列表):
            if 后代项['node'] is not None:
                标识列表.append(后代项['node']['record'].会话头['id'])
        return 标识列表

    @staticmethod
    def 标题文本(视图:dict)->str:
        '渲染标题文本'
        if 'unavailableCode' not in 视图 or 视图['unavailableCode'] is None:
            return 视图['text']
        return 视图['text']+' (title unavailable: '+str(视图['unavailableCode'])+')'
