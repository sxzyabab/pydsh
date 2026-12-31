from __future__ import annotations
lazy from typing import TYPE_CHECKING as 仅类型检查
lazy from collections.abc import Callable as 可调用
lazy from dataclasses import dataclass as 数据类
lazy from ...依赖.cordis import 服务
lazy from ...内核.会话 import 会话,会话事件工具
lazy from ...模型后端.llm import 调用配置工具
lazy from . import 异常,观测,查询,读取
lazy from .异常 import (
    会话查询错误,会话查询已中止,会话状态不可信,会话已损坏,会话来源冲突,
    会话不存在,会话事件不存在,会话查询索引失败,会话查询游标非法,
    会话查询过滤非法,会话查询上限非法,会话查询文本非法,会话谱系非法,
    会话表面非法,会话查询窗口非法,会话持久化失败,会话搜索未启用,
    会话查询游标过期,
)
lazy from .观测.配置 import (
    会话查询读取窗口上限,
    会话查询默认持久检查并发,
    会话查询默认准备会话缓存大小,
)
lazy from .查询.游标 import 检索游标
lazy from .读取.语料库 import 会话语料库,投影拒绝,投影兑现
lazy from .读取.文档 import 搜索文档构建工具
lazy from .查询.过滤 import 查询过滤
lazy from .读取.来源 import 会话头检查
lazy from .读取.抽取 import 事件文本抽取
lazy from .观测.追踪 import 会话追踪工具,完整谱系,不完整谱系
lazy from .查询.标题折叠 import 标题折叠工具,标题快照
lazy from .读取.列表元数据 import 列表元数据投影定义
lazy from .观测.观测 import 会话观测,会话观测读取器
lazy from .读取.冷读 import 冷读工具
if 仅类型检查:
    from ...依赖.cordis import 上下文
    from ...内核.会话 import 会话
    from .读取.语料库 import 逻辑源
    from .查询.标题折叠 import 标题快照 as 标题快照类型
    from .观测.追踪 import 事件追踪,会话谱系
    from .观测.观测 import 会话观测 as 会话观测类型

__all__=[
    '包名','会话查询引擎',
    '会话查询错误','会话查询已中止','会话状态不可信','会话已损坏','会话来源冲突',
    '会话不存在','会话事件不存在','会话查询索引失败','会话查询游标非法',
    '会话查询过滤非法','会话查询上限非法','会话查询文本非法','会话谱系非法',
    '会话表面非法','会话查询窗口非法','会话持久化失败','会话搜索未启用',
    '会话查询游标过期',
    '会话查询读取窗口上限','会话查询默认持久检查并发',
    '会话查询默认准备会话缓存大小',
    '检索游标','会话头检查','事件文本抽取',
    '搜索文档构建工具',
    '查询过滤',
    '会话观测','会话观测读取器','冷读工具',
    '列表元数据投影定义',
    '投影拒绝','投影兑现','完整谱系','不完整谱系',
]

包名='@deepseek-ai/dsh-session-query'


@数据类(frozen=True)
class 标题观察:
    '一次标题折叠。没有标题事件时组回字典不写 title'
    会话:dict
    继承事件数:int
    标题:标题快照|None=None

    def 转字典(自身)->dict:
        '交给别的包时按原键组回'
        结果={'session':自身.会话,'inheritedEventCount':自身.继承事件数}
        if 自身.标题 is not None:#有标题才写这个键
            结果['title']=自身.标题.转字典()
        return 结果


class 会话查询引擎(服务):
    '以 sessionQuery 名安装的会话检索服务；活会话优先'
    def __init__(自身,上下文:上下文,配置:dict|None=None):
        '以 sessionQuery 名安装服务'
        if 配置 is None:
            配置={}
        super().__init__(上下文,'sessionQuery')
        窗口上限=配置['readWindowMax'] if 'readWindowMax' in 配置 else 会话查询读取窗口上限
        if isinstance(窗口上限,bool) or (not isinstance(窗口上限,int)) or 窗口上限<0:
            raise 会话查询错误('session-query: readWindowMax 必须是非负整数')
        持久并发=配置['persistedInspectConcurrency'] if 'persistedInspectConcurrency' in 配置 else 会话查询默认持久检查并发
        if isinstance(持久并发,bool) or (not isinstance(持久并发,int)) or 持久并发<1:
            raise 会话查询错误('session-query: persistedInspectConcurrency 必须是正整数')
        缓存大小=配置['preparedSessionCacheSize'] if 'preparedSessionCacheSize' in 配置 else 会话查询默认准备会话缓存大小
        if isinstance(缓存大小,bool) or (not isinstance(缓存大小,int)) or 缓存大小<1:
            raise 会话查询错误('session-query: preparedSessionCacheSize 必须是正整数')
        自身._读取窗口上限=窗口上限
        自身._语料库=会话语料库(上下文,持久并发)
        自身._观测=会话观测读取器(上下文,自身._语料库,缓存大小)
        自身.__dict__[服务.初始化]=自身._初始化

    def observeSession(自身,会话标识:str,选项:dict|None=None)->会话观测类型:
        '活优先点观察；方法名 observeSession 为线协议调用面原样保留'
        return 自身._观测.读(会话标识,选项)

    def _初始化(自身):
        '依赖就绪后登记列表元数据投影。本仓登记返回拆除器，读状态走注册表'
        自身.所属上下文.sessionProjections.登记(列表元数据投影定义)

    def 读取列表元数据(自身,会话:会话)->object:
        '读取一条活会话或已准备会话的列表摘要：是否还没开过轮次，以及最近人类提示时刻'
        return 自身.所属上下文.sessionProjections.状态(会话,'sessionListMetadata')

    def 搜索会话(自身,请求:dict,执行上下文:object=None)->object:
        '在优先活会话的逻辑语料上检索，并按会话分组。子类实现'
        raise NotImplementedError('SessionQueryEngine.searchSessions')

    def 搜索事件(自身,请求:dict,执行上下文:object=None)->object:
        '在一条优先活会话的逻辑会话内检索事件。子类实现'
        raise NotImplementedError('SessionQueryEngine.searchEvents')

    def 列出会话(自身,信号:object=None)->list:
        '用优先活会话的记录列出完整逻辑语料'
        return 自身._语料库.列出会话(信号)

    def 读取会话(自身,会话号:str)->逻辑源:
        '读取并回放校验一条完整逻辑会话日志，且不把它变成活会话'
        加载结果=自身._语料库.加载(会话号)
        会话.创建(会话号,加载结果.事件,加载结果.会话头,加载结果.继承事件数)
        return 加载结果

    def 过滤会话(自身,过滤器列表:list,信号:object=None)->list:
        '用与提供方无关的谓词过滤完整逻辑语料'
        物化过滤器=查询过滤.物化会话过滤器(过滤器列表)#先脱离调用方还能改的那份
        return 查询过滤.过滤会话(自身._语料库.列出会话(信号),物化过滤器)

    def 读取标题(自身,会话号:str,信号:object=None)->标题快照类型|None:
        '折叠最新标题；日志没有标题事件时为 None'
        结果=自身._投影标题([会话号],信号)[0]
        if isinstance(结果,投影拒绝):
            raise 结果.原因
        return 结果.投影值.标题

    def 读取标题快照(自身,会话号:str,信号:object=None)->标题观察:
        '折叠最新标题，并返回同一次语料观察的源头'
        结果=自身._投影标题([会话号],信号)[0]
        if isinstance(结果,投影拒绝):
            raise 结果.原因
        return 结果.投影值

    def 批量读取标题快照(自身,会话号列表:list,信号:object=None)->list:
        '在一次可取消的语料观察里为去重后的会话折叠标题'
        return 自身._投影标题(会话号列表,信号)

    def _投影标题(自身,会话号列表:list,信号:object)->list:
        '进程内折叠标题。交给别的包时再组回字典'
        def 投影(观察源:逻辑源)->标题观察:
            '从事件折叠标题并组装观察'
            return 标题观察(
                调用配置工具.结构化克隆(观察源.会话头),
                观察源.继承事件数,
                标题折叠工具.折叠(观察源.事件),
            )
        return 自身._语料库.批量投影(会话号列表,投影,信号)

    def 列出事件(自身,会话号:str)->tuple:
        '列出一条逻辑会话的轻量原始日志事件记录'
        加载结果=自身._语料库.加载(会话号)
        return 会话追踪工具.事件记录(会话号,加载结果.事件)

    def 过滤事件(自身,会话号:str,过滤器列表:list)->list:
        '用与提供方无关的过滤器扫描第一方语义事件文档'
        物化过滤器=查询过滤.物化事件过滤器(过滤器列表)#先脱离调用方还能改的那份
        加载结果=自身._语料库.加载(会话号)
        文档列表=搜索文档构建工具.构建(会话号,加载结果.事件)
        return 查询过滤.过滤事件文档(文档列表,物化过滤器)

    def 读取面(自身,会话号:str)->dict:
        '从一次语料观察读取一条会话当前完整的模型可见面'
        加载结果=自身._语料库.加载(会话号)
        事件列表=加载结果.事件
        return {
            'session':调用配置工具.结构化克隆(加载结果.会话头),
            'inheritedEventCount':加载结果.继承事件数,
            'capturedThroughSeq':事件列表[-1].序号 if len(事件列表)>0 else None,
            'events':会话追踪工具.当前面事件(会话号,事件列表),
        }

    def 追踪会话谱系(自身,会话号:str,信号:object=None)->会话谱系:
        '从一次语料观察追踪已知祖先与后代'
        记录列表=自身._语料库.列出会话(信号)
        return 会话追踪工具.追踪会话(记录列表,会话号)

    def 追踪事件关系(自身,请求:dict,信号:object=None)->事件追踪:
        '追踪一条事件的直接位置替换与被引用源事件'
        加载结果=自身._语料库.加载(请求['sessionId'],信号)
        return 会话追踪工具.追踪事件(请求['sessionId'],加载结果.事件,请求['seq'])

    def 读取事件(自身,请求:dict,信号:object=None)->dict:
        '读取一条完整事件，外加有界的原始日志上下文窗口'
        前窗口=自身._读取窗口('before',请求['before'] if 'before' in 请求 else None)
        后窗口=自身._读取窗口('after',请求['after'] if 'after' in 请求 else None)
        return 自身._内部读取事件(请求['sessionId'],请求['seq'],前窗口,后窗口,信号)

    def _内部读取事件(自身,会话号:str,序号:int,前窗口:int,后窗口:int,信号:object=None)->dict:
        '读取目标事件与相邻窗口'
        加载结果=自身._语料库.加载(会话号,信号)
        事件列表=加载结果.事件
        目标=事件列表[序号] if 序号<len(事件列表) else None
        if 目标 is None or 目标.序号!=序号:
            raise 会话事件不存在('会话 "'+str(会话号)+'" 没有 seq '+str(序号)+' 的事件')
        起点=max(0,序号-前窗口)
        终点=min(len(事件列表)-1,序号+后窗口)
        目标快照=会话事件工具.快照会话事件(目标)
        窗口事件=[]
        for 事件 in 事件列表[起点:终点+1]:
            窗口事件.append(目标快照 if 事件 is 目标 else 会话事件工具.快照会话事件(事件))#同一对象不再拍第二次
        return {
            'session':调用配置工具.结构化克隆(加载结果.会话头),
            'inheritedEventCount':加载结果.继承事件数,
            'target':目标快照.转字典(),
            'events':[事件.转字典() for 事件 in 窗口事件],
            'startSeq':起点,
            'endSeq':终点,
        }

    def _读取窗口(自身,名:str,窗口值:object)->int:
        '校验 before/after 窗口参数'
        if 窗口值 is None:
            return 0
        if isinstance(窗口值,bool) or (not isinstance(窗口值,int)) or 窗口值<0 or 窗口值>自身._读取窗口上限:
            raise 会话查询窗口非法(名+' 必须是 0 到 '+str(自身._读取窗口上限)+' 之间的整数')
        return 窗口值

会话查询引擎.依赖=['sessions']#与其它后端一样只挂会话运行时
default=会话查询引擎#Cordis 插件槽
