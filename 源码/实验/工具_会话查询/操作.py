'盖在会话检索服务能力上的工具操作编排'
from __future__ import annotations
lazy from collections.abc import Callable as 可调用
lazy from typing import TYPE_CHECKING as 仅类型检查
lazy from ...会话检索.会话查询 import 会话查询游标非法,会话查询过滤非法,不完整谱系
if 仅类型检查:
    from ...依赖.cordis import 上下文
lazy from .入参 import 查询入参工具
lazy from .呈现 import 查询呈现工具
lazy from .服务边界 import 查询服务边界工具,工具会话查询错误,会话查询工具未授权
lazy from .工作区访问 import 工作区访问工具

class 查询操作工具:
    '会话查询五个工具操作的编排'
    @staticmethod
    def 执行会话搜索(上下文:上下文,查询文本:str,session_ids:list|None,created_at_from:str|None,
                      created_at_to:str|None,parent_session_ids:list|None,include_root_sessions:bool|None,
                      availability:list|None,event_seq_from:int|None,event_seq_to:int|None,
                      event_time_from:str|None,event_time_to:str|None,event_types:list|None,
                      event_surfaces:list|None,执行上下文:object,最大结果数:int)->str:
        '执行跨会话检索'
        #没有工作区就不能跨会话搜
        调用方=工作区访问工具.调用方(执行上下文)
        工作目录=调用方['header']['cwd'] if 'cwd' in 调用方['header'] else None
        if 工作目录 is None:
            raise 会话查询工具未授权('cross-session search is unavailable because the caller session has no workspace')
        查询=查询入参工具.规范化查询(查询文本)
        会话过滤器=查询入参工具.构建会话过滤器(session_ids,created_at_from,created_at_to,availability)
        事件过滤器=查询入参工具.构建事件过滤器(event_seq_from,event_seq_to,event_time_from,event_time_to,
                                   event_types,event_surfaces)
        #父过滤里的 None 表示根会话；可见父一个不剩就直接空结果
        请求父列表=查询入参工具.物化父会话号列表(parent_session_ids)
        是含根=include_root_sessions is True
        if 请求父列表 is not None or 是含根:
            授权父集合=工作区访问工具.授权会话号列表(上下文,调用方,请求父列表 if 请求父列表 is not None else [],None) if 请求父列表 is not None else set()
            父值=list(授权父集合) if 请求父列表 is not None else []
            if 是含根:
                父值.append(None)
            if len(父值)==0:
                return 查询呈现工具.格式化空会话搜索()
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
            return 查询服务边界工具.调用(上下文,信号,'session search',执行搜索)
        def 接受命中(命中:object)->bool:
            '排除调用方且工作区授权'
            return 命中.会话头['id']!=调用方['id'] and 工作区访问工具.记录已授权(命中,调用方)
        集合=查询操作工具.收集页(最大结果数,信号,请求页,接受命中)
        命中列表=集合['items']
        父号列表=[命中.会话头['parentSession'] for 命中 in 命中列表 if 'parentSession' in 命中.会话头 and 命中.会话头['parentSession'] is not None]
        授权父集合=工作区访问工具.授权会话号列表(上下文,调用方,父号列表,信号)
        标题表=工作区访问工具.读取标题表(上下文,调用方,[命中.会话头['id'] for 命中 in 命中列表],信号)
        return 查询呈现工具.格式化会话搜索(集合,标题表,授权父集合)

    @staticmethod
    def 执行事件搜索(上下文:上下文,会话标识:str|None,查询文本:str,seq_from:int|None,seq_to:int|None,
                      time_from:str|None,time_to:str|None,event_types:list|None,surfaces:list|None,
                     执行上下文:object,最大结果数:int)->str:
        '执行会话内事件检索'
        #授权目标并归一查询
        调用方=工作区访问工具.调用方(执行上下文)
        会话号=工作区访问工具.目标号({'session_id':会话标识},调用方)
        信号=None
        工作区访问工具.授权目标(上下文,调用方,会话号,信号)
        查询=查询入参工具.规范化查询(查询文本)
        区间=查询入参工具.序号区间(seq_from,seq_to)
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
        标题=工作区访问工具.读取标题(上下文,调用方,会话号,信号)
        if 'from' in 区间 and 'to' in 区间 and 区间['from']>区间['to']:
            return 查询呈现工具.格式化事件搜索(会话号,标题,{'items':[],'capped':False})
        #空区间已经返回；其余翻页后渲染
        过滤器=查询入参工具.构建事件过滤器(区间['from'] if 'from' in 区间 else None,
                             区间['to'] if 'to' in 区间 else None,
                             time_from,time_to,event_types,surfaces)
        def 请求页(游标:object)->object:
            '取一页事件检索'
            请求={'sessionId':会话号,'query':查询,'filters':过滤器}
            if 游标 is not None:
                请求['cursor']=游标
            def 执行搜索():
                '调用检索引擎'
                return 上下文.sessionQuery.搜索事件(请求,{'signal':信号})
            页=查询服务边界工具.调用(上下文,信号,'event search',执行搜索)
            工作区访问工具.校验观察目标已授权(调用方,会话号,页.会话头)
            return 页
        def 全收(页条目:object)->bool:
            '事件页不过滤条目'
            return True
        集合=查询操作工具.收集页(最大结果数,信号,请求页,全收)
        return 查询呈现工具.格式化事件搜索(会话号,标题,集合)

    @staticmethod
    def 执行会话谱系(上下文:上下文,会话标识:str|None,执行上下文:object)->str:
        '执行会话谱系追踪'
        调用方=工作区访问工具.调用方(执行上下文)
        会话号=工作区访问工具.目标号({'session_id':会话标识},调用方)
        信号=None
        工作区访问工具.授权目标(上下文,调用方,会话号,信号)
        def 执行追踪():
            '追踪谱系'
            return 上下文.sessionQuery.追踪会话谱系(会话号,信号)
        谱系=查询服务边界工具.调用(上下文,信号,'session lineage trace',执行追踪)
        工作区访问工具.校验观察目标已授权(调用方,会话号,谱系.目标.会话头)
        #祖先由近到远，碰到不可见的就是边界，再远的不给模型
        祖先列表=[]
        祖先边界=False
        for 祖先 in 谱系.祖先:
            if not 工作区访问工具.记录已授权(祖先,调用方):
                祖先边界=True
                break
            祖先列表.append(祖先)
        if len(祖先列表)==len(谱系.祖先) and isinstance(谱系,不完整谱系):
            祖先边界=True
        后代列表=工作区访问工具.授权后代(谱系.后代,调用方)
        可见号列表=[谱系.目标.会话头['id'],*[记录.会话头['id'] for 记录 in 祖先列表],*工作区访问工具.后代号列表(后代列表)]
        标题表=工作区访问工具.读取标题表(上下文,调用方,可见号列表,信号)
        return 查询呈现工具.格式化会话谱系(谱系,祖先列表,祖先边界,后代列表,标题表)

    @staticmethod
    def 执行事件追踪(上下文:上下文,会话标识:str|None,seq:int,执行上下文:object)->str:
        '执行事件关系追踪'
        if isinstance(seq,bool) or (not isinstance(seq,int)) or seq<0:
            raise 会话查询过滤非法('seq 必须是非负整数')
        调用方=工作区访问工具.调用方(执行上下文)
        会话号=工作区访问工具.目标号({'session_id':会话标识},调用方)
        信号=None
        工作区访问工具.授权目标(上下文,调用方,会话号,信号)
        def 执行追踪():
            '追踪事件'
            return 上下文.sessionQuery.追踪事件关系({'sessionId':会话号,'seq':seq},信号)
        追踪=查询服务边界工具.调用(上下文,信号,'event trace',执行追踪)
        工作区访问工具.校验观察目标已授权(调用方,会话号,上下文.sessionQuery.读取会话(会话号).会话头)
        标题=工作区访问工具.读取标题(上下文,调用方,会话号,信号)
        return 查询呈现工具.格式化事件追踪(会话号,标题,追踪)

    @staticmethod
    def 执行事件读取(上下文:上下文,会话标识:str|None,seq:int,before:int|None,after:int|None,
                     执行上下文:object)->str:
        '执行带邻域的事件读取'
        if isinstance(seq,bool) or (not isinstance(seq,int)) or seq<0:
            raise 会话查询过滤非法('seq 必须是非负整数')
        if before is not None and (isinstance(before,bool) or (not isinstance(before,int)) or before<0):
            raise 会话查询过滤非法('before 必须是非负整数')
        if after is not None and (isinstance(after,bool) or (not isinstance(after,int)) or after<0):
            raise 会话查询过滤非法('after 必须是非负整数')
        调用方=工作区访问工具.调用方(执行上下文)
        会话号=工作区访问工具.目标号({'session_id':会话标识},调用方)
        信号=None
        工作区访问工具.授权目标(上下文,调用方,会话号,信号)
        请求={'sessionId':会话号,'seq':seq}
        if before is not None:
            请求['before']=before
        if after is not None:
            请求['after']=after
        def 执行读取():
            '读取事件窗口'
            return 上下文.sessionQuery.读取事件(请求,信号)
        窗口=查询服务边界工具.调用(上下文,信号,'event read',执行读取)
        工作区访问工具.校验观察目标已授权(调用方,会话号,窗口['session'])
        标题=工作区访问工具.读取标题(上下文,调用方,会话号,信号)
        return 查询呈现工具.格式化事件读取(会话号,标题,窗口)

    @staticmethod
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
