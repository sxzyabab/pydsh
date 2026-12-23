'查询语句与游标：文档 CTE、绑定参数、分页包装与游标编解码'
from __future__ import annotations
from typing import TYPE_CHECKING as 仅类型检查
from collections.abc import Callable as 可调用
import json
from ...基础设施.通用工具 import 紧凑json编码,字节转base64url,base64url转字节,utf8字节数
from ..会话查询 import (
    会话查询游标非法,会话查询游标过期,检索游标,
)
from .查询 import (
    FTS高亮开始,FTS高亮结束,
    校验可移植绑定数,校验Fts5外层谓词数,
    引用Fts数据,构建会话Where,构建事件Where,
)
from .检索数据 import 检索页,非法游标,索引已关闭
if 仅类型检查:
    from .查询 import 会话检索请求,事件检索请求
    from .观察 import 持久化绑定

__all__=[
    '分页','编码游标','解码游标','选中文档sql','选中文档参数','查询会话','查询事件',
]

def 分页(行列表:list,限制:int,转换:可调用,下一游标:可调用,偏移:int)->检索页:
    '分页包装'
    还有更多=len(行列表)>限制
    条目=[转换(行) for 行 in 行列表[:限制]]
    if 还有更多:
        return 检索页(条目,检索游标.标记(下一游标(偏移+限制)),True)
    return 检索页(条目)

def 编码游标(载荷:dict)->str:
    '编码不透明游标'
    文本=紧凑json编码(载荷,排序键=True)
    return 检索游标.标记(字节转base64url(文本.encode('utf-8')))

def 解码游标(游标:str,实例:str,范围:str,指纹:str,世代:str,偏移期望:int|None=None)->int:
    '解码并校验游标'
    try:
        载荷=json.loads(base64url转字节(游标).decode('utf-8'))
    except BaseException as 错误:
        raise 非法游标(错误)
    if (
        载荷['version']!=1
        or 载荷['instance']!=实例
        or 载荷['scope']!=范围
        or 载荷['fingerprint']!=指纹
        or isinstance(载荷['offset'],bool) or not isinstance(载荷['offset'],int)
        or 载荷['offset']<0
    ):
        raise 非法游标(会话查询游标非法('游标不属于这个归一化请求'))
    # 世代对不上是语料变了，按过期拒绝，不算游标本身非法
    if 载荷['generation']!=世代:
        raise 会话查询游标过期('session-search 游标已过期，因为相关语料已变化')
    return 载荷['offset']

def 选中文档sql()->str:
    '选中文档 SQL CTE'
    # 持久文档和活文档各查一遍，再用高亮标记的字节数当匹配次数
    return '''WITH candidates AS (
      SELECT
        pd.session_id AS session_id,
        ps.version AS version,
        ps.created_at AS created_at,
        ps.cwd AS cwd,
        ps.parent_session AS parent_session,
        ps.seed_length AS seed_length,
        ps.delegation_depth AS delegation_depth,
        ps.agent_preset AS agent_preset,
        0 AS live,
        1 AS persisted,
        CAST(pd.seq AS INTEGER) AS seq,
        pd.type AS type,
        CAST(pd.time AS INTEGER) AS time,
        pd.surface AS surface,
        highlight(persisted_docs, 0, ?, ?) AS marked_text,
        CAST(pd.codepoint_length AS INTEGER) AS document_length
      FROM persisted_docs AS pd
      JOIN persisted_sessions AS ps ON ps.id = pd.session_id
      WHERE persisted_docs MATCH ?
        AND ? = 1
        AND NOT EXISTS (SELECT 1 FROM live_sessions AS ls WHERE ls.id = pd.session_id)
      UNION ALL
      SELECT
        ld.session_id AS session_id,
        ls.version AS version,
        ls.created_at AS created_at,
        ls.cwd AS cwd,
        ls.parent_session AS parent_session,
        ls.seed_length AS seed_length,
        ls.delegation_depth AS delegation_depth,
        ls.agent_preset AS agent_preset,
        1 AS live,
        CASE WHEN ? = 1 THEN ls.persisted ELSE 0 END AS persisted,
        CAST(ld.seq AS INTEGER) AS seq,
        ld.type AS type,
        CAST(ld.time AS INTEGER) AS time,
        ld.surface AS surface,
        highlight(live_docs, 0, ?, ?) AS marked_text,
        CAST(ld.codepoint_length AS INTEGER) AS document_length
      FROM temp.live_docs AS ld
      JOIN temp.live_sessions AS ls ON ls.id = ld.session_id
      WHERE live_docs MATCH ?
    ), matched AS (
      SELECT *,
        (
          length(CAST(marked_text AS BLOB))
          - length(CAST(replace(marked_text, ?, '') AS BLOB))
        ) / ? AS match_count
      FROM candidates
    )'''

def 选中文档参数(查询:str,持久可见:bool)->list:
    '选中文档绑定参数'
    表达式=引用Fts数据(查询)
    可见=1 if 持久可见 else 0
    标记字节=utf8字节数(FTS高亮开始)
    # 持久支和活支各要一个可见标志，标记字节数用来数高亮次数
    return [
        FTS高亮开始,FTS高亮结束,表达式,可见,可见,
        FTS高亮开始,FTS高亮结束,表达式,
        FTS高亮开始,标记字节,
    ]

def 查询会话(引擎:object,请求:会话检索请求,偏移:int,持久化绑定:持久化绑定)->list:
    '查会话命中行'
    选中=选中文档sql()
    会话where=构建会话Where(请求.会话过滤器)
    事件where=构建事件Where(请求.事件过滤器)
    校验Fts5外层谓词数(会话where.外层谓词数+事件where.外层谓词数)
    条件=[会话where.条件片段,事件where.条件片段]
    条件文本=' AND '.join([片段 for 片段 in 条件 if 片段])
    绑定=[
        *选中文档参数(请求.查询文本,持久化绑定.服务 is not None),
        *会话where.绑定参数,*事件where.绑定参数,
        请求.页大小+1,偏移,
    ]
    校验可移植绑定数(len(绑定))
    # 每个会话只留匹配次数最高的一条文档
    语句=f'''
        {选中},
        filtered AS (
          SELECT * FROM matched {'' if 条件文本=='' else f'WHERE {条件文本}'}
        ),
        ranked AS (
          SELECT *, ROW_NUMBER() OVER (
            PARTITION BY session_id
            ORDER BY match_count DESC, document_length ASC, time DESC, seq DESC
          ) AS event_rank
          FROM filtered
        )
        SELECT * FROM ranked
        WHERE event_rank = 1
        ORDER BY match_count DESC, document_length ASC, time DESC, session_id ASC, seq DESC
        LIMIT ? OFFSET ?
    '''
    return 引擎._库.execute(语句,绑定).fetchall()

def 查询事件(引擎:object,请求:事件检索请求,偏移:int,持久化绑定:持久化绑定)->list:
    '查事件命中行'
    选中=选中文档sql()
    事件where=构建事件Where(请求.过滤器)
    校验Fts5外层谓词数(1+事件where.外层谓词数)
    条件=['session_id = ?',事件where.条件片段]
    条件文本=' AND '.join([片段 for 片段 in 条件 if 片段])
    绑定=[
        *选中文档参数(请求.查询文本,持久化绑定.服务 is not None),
        请求.会话标识,*事件where.绑定参数,
        请求.页大小+1,偏移,
    ]
    校验可移植绑定数(len(绑定))
    语句=f'''
        {选中}
        SELECT * FROM matched
        WHERE {条件文本}
        ORDER BY match_count DESC, document_length ASC, time DESC, seq DESC
        LIMIT ? OFFSET ?
    '''
    return 引擎._库.execute(语句,绑定).fetchall()
