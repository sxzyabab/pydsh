'盖在会话检索服务能力上的工具操作编排'
from __future__ import annotations
from collections.abc import Callable as 可调用
from typing import TYPE_CHECKING as 仅类型检查
from ...会话检索.会话查询 import 会话查询游标非法,会话查询过滤非法,不完整谱系
if 仅类型检查:
    from ...依赖.cordis import 上下文
from .入参 import 规范化查询,构建会话过滤器,构建事件过滤器,物化父会话号列表,序号区间
from .呈现 import (
    格式化空会话搜索,
    格式化会话搜索,
    格式化事件搜索,
    格式化会话谱系,
    格式化事件追踪,
    格式化事件读取,
)
from .服务边界 import 调用,工具会话查询错误,会话查询工具未授权
from .工作区访问 import (
    调用方 as 取调用方,
    目标号,
    授权目标,
    记录已授权,
    校验观察目标已授权,
    授权会话号列表,
    读取标题表,
    读取标题,
    授权后代,
    后代号列表,
)

def 执行会话搜索(上下文:上下文,参数:dict,执行上下文:object,最大结果数:int)->str:
    '执行跨会话检索'
    #没有工作区就不能跨会话搜
    调用方=取调用方(执行上下文)
    工作目录=调用方['header']['cwd'] if 'cwd' in 调用方['header'] else None
    if 工作目录 is None:
        raise 会话查询工具未授权('cross-session search is unavailable because the caller session has no workspace')
    查询=规范化查询(参数['query'])
    会话过滤器=构建会话过滤器(参数)
    事件过滤器=构建事件过滤器({
        #模型侧参数可选，缺省表示不加该约束
        'seqFrom':参数['event_seq_from'] if 'event_seq_from' in 参数 else None,
        'seqTo':参数['event_seq_to'] if 'event_seq_to' in 参数 else None,
        'timeFrom':参数['event_time_from'] if 'event_time_from' in 参数 else None,
        'timeTo':参数['event_time_to'] if 'event_time_to' in 参数 else None,
        'eventTypes':参数['event_types'] if 'event_types' in 参数 else None,
        'surfaces':参数['event_surfaces'] if 'event_surfaces' in 参数 else None,
    })
    #父过滤里的 None 表示根会话；可见父一个不剩就直接空结果
    请求父列表=物化父会话号列表(参数['parent_session_ids'] if 'parent_session_ids' in 参数 else None)
    是含根='include_root_sessions' in 参数 and 参数['include_root_sessions'] is True
    if 请求父列表 is not None or 是含根:
        授权父集合=授权会话号列表(上下文,调用方,请求父列表 if 请求父列表 is not None else [],None) if 请求父列表 is not None else set()
        父值=list(授权父集合) if 请求父列表 is not None else []
        if 是含根:
            父值.append(None)
        if len(父值)==0:
            return 格式化空会话搜索()
        会话过滤器.append({'kind':'parent','values':父值})
    #强制本工作区，翻页后再授权父会话并渲染
    会话过滤器.append({'kind':'cwd','values':[工作目录]})
    信号=None
    def 请求页(游标:object)->object:
        '取一页会话检索'
        请求={'query':查询,'sessionFilters':会话过滤器,'eventFilters':事件过滤器}
        if 游标 is not None:
            请求['cursor']=游标
        def 执行搜索():
            '调用检索引擎'
            return 上下文.sessionQuery.搜索会话(请求,{'signal':信号})
        return 调用(上下文,信号,'session search',执行搜索)
    def 接受命中(命中:object)->bool:
        '排除调用方且工作区授权'
        return 命中.会话头['id']!=调用方['id'] and 记录已授权(命中,调用方)
    集合=收集页(最大结果数,信号,请求页,接受命中)
    命中列表=集合['items']
    父号列表=[命中.会话头['parentSession'] for 命中 in 命中列表 if 'parentSession' in 命中.会话头 and 命中.会话头['parentSession'] is not None]
    授权父集合=授权会话号列表(上下文,调用方,父号列表,信号)
    标题表=读取标题表(上下文,调用方,[命中.会话头['id'] for 命中 in 命中列表],信号)
    return 格式化会话搜索(集合,标题表,授权父集合)

def 执行事件搜索(上下文:上下文,参数:dict,执行上下文:object,最大结果数:int)->str:
    '执行会话内事件检索'
    #授权目标并归一查询
    调用方=取调用方(执行上下文)
    会话号=目标号(参数,调用方)
    信号=None
    授权目标(上下文,调用方,会话号,信号)
    查询=规范化查询(参数['query'])
    区间=序号区间(参数['seq_from'] if 'seq_from' in 参数 else None,参数['seq_to'] if 'seq_to' in 参数 else None)
    if 会话号==调用方['id']:
        #当前步骤还没进日志，从步骤起点往前截才是完整检索
        步骤起点=next((事件 for 事件 in reversed(调用方['events']) if 事件.类型=='step/start'),None)
        if 步骤起点 is None:
            raise 工具会话查询错误(
                'current-session search requires an active step boundary',
                'SESSION_QUERY_TOOL_NO_CURRENT_STEP',
            )
        if 'to' in 区间:
            区间['to']=min(区间['to'],步骤起点.序号-1)
        else:
            区间['to']=步骤起点.序号-1
    标题=读取标题(上下文,调用方,会话号,信号)
    if 'from' in 区间 and 'to' in 区间 and 区间['from']>区间['to']:
        return 格式化事件搜索(会话号,标题,{'items':[],'capped':False})
    #空区间已经返回；其余翻页后渲染
    过滤器=构建事件过滤器({
        'seqFrom':区间['from'] if 'from' in 区间 else None,
        'seqTo':区间['to'] if 'to' in 区间 else None,
        'timeFrom':参数['time_from'] if 'time_from' in 参数 else None,
        'timeTo':参数['time_to'] if 'time_to' in 参数 else None,
        'eventTypes':参数['event_types'] if 'event_types' in 参数 else None,
        'surfaces':参数['surfaces'] if 'surfaces' in 参数 else None,
    })
    def 请求页(游标:object)->object:
        '取一页事件检索'
        请求={'sessionId':会话号,'query':查询,'filters':过滤器}
        if 游标 is not None:
            请求['cursor']=游标
        def 执行搜索():
            '调用检索引擎'
            return 上下文.sessionQuery.搜索事件(请求,{'signal':信号})
        页=调用(上下文,信号,'event search',执行搜索)
        校验观察目标已授权(调用方,会话号,页.会话头)
        return 页
    def 全收(页条目:object)->bool:
        '事件页不过滤条目'
        return True
    集合=收集页(最大结果数,信号,请求页,全收)
    return 格式化事件搜索(会话号,标题,集合)

def 执行会话谱系(上下文:上下文,参数:dict,执行上下文:object)->str:
    '执行会话谱系追踪'
    调用方=取调用方(执行上下文)
    会话号=目标号(参数,调用方)
    信号=None
    授权目标(上下文,调用方,会话号,信号)
    def 执行追踪():
        '追踪谱系'
        return 上下文.sessionQuery.追踪会话谱系(会话号,信号)
    谱系=调用(上下文,信号,'session lineage trace',执行追踪)
    校验观察目标已授权(调用方,会话号,谱系.目标.会话头)
    #祖先由近到远，碰到不可见的就是边界，再远的不给模型
    祖先列表=[]
    祖先边界=False
    for 祖先 in 谱系.祖先:
        if not 记录已授权(祖先,调用方):
            祖先边界=True
            break
        祖先列表.append(祖先)
    if len(祖先列表)==len(谱系.祖先) and isinstance(谱系,不完整谱系):
        祖先边界=True
    后代列表=授权后代(谱系.后代,调用方)
    可见号列表=[谱系.目标.会话头['id'],*[记录.会话头['id'] for 记录 in 祖先列表],*后代号列表(后代列表)]
    标题表=读取标题表(上下文,调用方,可见号列表,信号)
    return 格式化会话谱系(谱系,祖先列表,祖先边界,后代列表,标题表)

def 执行事件追踪(上下文:上下文,参数:dict,执行上下文:object)->str:
    '执行事件关系追踪'
    序号值=参数['seq']
    if isinstance(序号值,bool) or (not isinstance(序号值,int)) or 序号值<0:
        raise 会话查询过滤非法('seq 必须是非负整数')
    调用方=取调用方(执行上下文)
    会话号=目标号(参数,调用方)
    信号=None
    授权目标(上下文,调用方,会话号,信号)
    def 执行追踪():
        '追踪事件'
        return 上下文.sessionQuery.追踪事件关系({'sessionId':会话号,'seq':参数['seq']},信号)
    追踪=调用(上下文,信号,'event trace',执行追踪)
    校验观察目标已授权(调用方,会话号,上下文.sessionQuery.读取会话(会话号).会话头)
    标题=读取标题(上下文,调用方,会话号,信号)
    return 格式化事件追踪(会话号,标题,追踪)

def 执行事件读取(上下文:上下文,参数:dict,执行上下文:object)->str:
    '执行带邻域的事件读取'
    序号值=参数['seq']
    if isinstance(序号值,bool) or (not isinstance(序号值,int)) or 序号值<0:
        raise 会话查询过滤非法('seq 必须是非负整数')
    前界=参数['before'] if 'before' in 参数 else None
    if 前界 is not None and (isinstance(前界,bool) or (not isinstance(前界,int)) or 前界<0):
        raise 会话查询过滤非法('before 必须是非负整数')
    后界=参数['after'] if 'after' in 参数 else None
    if 后界 is not None and (isinstance(后界,bool) or (not isinstance(后界,int)) or 后界<0):
        raise 会话查询过滤非法('after 必须是非负整数')
    调用方=取调用方(执行上下文)
    会话号=目标号(参数,调用方)
    信号=None
    授权目标(上下文,调用方,会话号,信号)
    请求={'sessionId':会话号,'seq':参数['seq']}
    if 'before' in 参数 and 参数['before'] is not None:
        请求['before']=参数['before']
    if 'after' in 参数 and 参数['after'] is not None:
        请求['after']=参数['after']
    def 执行读取():
        '读取事件窗口'
        return 上下文.sessionQuery.读取事件(请求,信号)
    窗口=调用(上下文,信号,'event read',执行读取)
    校验观察目标已授权(调用方,会话号,窗口['session'])
    标题=读取标题(上下文,调用方,会话号,信号)
    return 格式化事件读取(会话号,标题,窗口)

def 收集页(最大结果数:int,信号:object,请求:可调用,接受:可调用)->dict:
    '翻页收集直到上限或末页'
    条目列表=[]
    见过的游标=set()
    游标=None
    while True:
        页=请求(游标)
        页条目=页.条目
        for 条目 in 页条目:
            if not 接受(条目):
                continue
            if len(条目列表)==最大结果数:
                return {'items':条目列表,'capped':True}
            条目列表.append(条目)
        下一游标=页.下一游标 if 页.有下一游标 else None
        if 下一游标 is None:
            return {'items':条目列表,'capped':False}
        if 下一游标 in 见过的游标:
            raise 会话查询游标非法('session-search provider repeated a continuation cursor')
        见过的游标.add(下一游标)
        游标=下一游标
