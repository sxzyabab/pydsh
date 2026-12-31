'面向模型、且经工作区授权的会话历史检索与读取工具'
from __future__ import annotations
lazy from typing import TYPE_CHECKING as 仅类型检查,Annotated,Literal
lazy from pydantic import BaseModel,ConfigDict,Field
lazy from ...内核.工具 import 线上键
lazy from ...工具.超时 import 定时器延迟上限毫秒
lazy from . import (
    入参,
    工作区访问,
    服务边界,
    操作,
    呈现,
)
lazy from .操作 import 查询操作工具
lazy from .呈现 import 查询呈现工具
if 仅类型检查:
    from ...依赖.cordis import 上下文

包名='@deepseek-ai/dsh-tool-session-query'

默认最大搜索结果数=100
默认搜索超时毫秒=30000

class 会话查询配置(BaseModel):
    '会话查询工具的配置。缺席的键取默认值，未知键拒绝'
    model_config=ConfigDict(extra='forbid',populate_by_name=True,frozen=True)
    最大搜索结果数:int=Field(默认最大搜索结果数,alias='maxSearchResults',ge=1,description='一次搜索最多返回几条结果')
    搜索超时毫秒:int=Field(默认搜索超时毫秒,alias='searchTimeoutMs',ge=1,le=定时器延迟上限毫秒,description='一次搜索的墙钟上限')

提示词文本=(
    '用 session_search 查找先前会话里的相关工作，或用 session_event_search 搜索一个会话里更早的'
    '事件。搜索结果没有游标，范围是工作区。需要谱系、关系或精确数据时，顺着有用的命中继续用 '
    'session_trace、session_event_trace 或 session_event_read。'
)

__all__=['包名','工具_会话查询插件','会话查询配置','默认最大搜索结果数','默认搜索超时毫秒']


class 工具_会话查询插件:
    '登记全部五个工具及其共享的模型指引'
    依赖=['tools','systemPrompt','sessionQuery']
    Config=会话查询配置

    def __init__(自身,上下文:上下文,配置值:会话查询配置):
        '记下上下文与已校验配置'
        自身.上下文=上下文
        自身.配置值=配置值

    def 初始化(自身):
        '登记五个工具，并挂上共享的模型指引'
        #部署上限直接取已校验配置
        上下文=自身.上下文
        部署配置=自身.配置值
        上下文.systemPrompt.段落('tool:session-query',113,提示词文本)

        @上下文.tools.登记(
            名称='session_search',
            描述='在调用方工作区里搜索先前的会话，并返回每个会话里最强的匹配事件。',
            呈现调用=查询呈现工具.呈现会话搜索调用,
            最长耗时=部署配置.搜索超时毫秒,
        )
        def 搜索会话(
            查询:Annotated[str,线上键('query'),'对先前会话历史的字面全文查询。'],
            会话列表:Annotated[list|None,线上键('session_ids'),'可选，要包含的会话 id。']=None,
            创建下界:Annotated[str|None,线上键('created_at_from'),'含端点的创建时间下界，带时区的 ISO 8601。']=None,
            创建上界:Annotated[str|None,线上键('created_at_to'),'含端点的创建时间上界，带时区的 ISO 8601。']=None,
            父会话列表:Annotated[list|None,线上键('parent_session_ids'),'可选，直接父会话 id。']=None,
            含根会话:Annotated[bool|None,线上键('include_root_sessions'),'在父会话筛选中包含没有父会话的会话。']=None,
            可用性:Annotated[list|None,线上键('availability'),'至少要有一种选中的来源可用性。']=None,
            事件序号下界:Annotated[int|None,线上键('event_seq_from'),'含端点的事件序号下界。']=None,
            事件序号上界:Annotated[int|None,线上键('event_seq_to'),'含端点的事件序号上界。']=None,
            事件时间下界:Annotated[str|None,线上键('event_time_from'),'含端点的事件时间下界，带时区的 ISO 8601。']=None,
            事件时间上界:Annotated[str|None,线上键('event_time_to'),'含端点的事件时间上界，带时区的 ISO 8601。']=None,
            事件类型:Annotated[list|None,线上键('event_types'),'要包含的事件类型。']=None,
            事件表面:Annotated[list|None,线上键('event_surfaces'),'要包含的事件表面。']=None,
            *,
            执行,
        )->str:
            '在调用方工作区里搜索先前的会话'
            return 查询操作工具.执行会话搜索(
                上下文,查询,会话列表,创建下界,创建上界,父会话列表,
                含根会话,可用性,事件序号下界,事件序号上界,
                事件时间下界,事件时间上界,事件类型,事件表面,
                执行,部署配置.最大搜索结果数,
            )

        @上下文.tools.登记(
            名称='session_event_search',
            描述='在一个已授权会话里搜索先前的事件；当前会话会排除正在执行这次调用的步骤。',
            呈现调用=查询呈现工具.呈现事件搜索调用,
            最长耗时=部署配置.搜索超时毫秒,
        )
        def 搜索事件(
            查询:Annotated[str,线上键('query'),'对目标会话的字面全文查询。'],
            会话标识:Annotated[str|None,线上键('session_id'),'目标会话 id。省略表示当前会话。']=None,
            序号下界:Annotated[int|None,线上键('seq_from'),'含端点的事件序号下界。']=None,
            序号上界:Annotated[int|None,线上键('seq_to'),'含端点的事件序号上界。']=None,
            时间下界:Annotated[str|None,线上键('time_from'),'含端点的事件时间下界，带时区的 ISO 8601。']=None,
            时间上界:Annotated[str|None,线上键('time_to'),'含端点的事件时间上界，带时区的 ISO 8601。']=None,
            事件类型:Annotated[list|None,线上键('event_types'),'要包含的事件类型。']=None,
            表面:Annotated[list|None,线上键('surfaces'),'要包含的事件表面。']=None,
            *,
            执行,
        )->str:
            '在一个已授权会话里搜索先前的事件'
            return 查询操作工具.执行事件搜索(
                上下文,会话标识,查询,序号下界,序号上界,时间下界,时间上界,
                事件类型,表面,执行,部署配置.最大搜索结果数,
            )

        @上下文.tools.登记(
            名称='session_trace',
            描述='读取一个会话周围已授权的会话谱系，包括完整的、可见的祖先和后代关系。',
            呈现调用=查询呈现工具.呈现会话谱系调用,
        )
        def 追踪会话(
            会话标识:Annotated[str|None,线上键('session_id'),'目标会话 id。省略表示当前会话。']=None,
            *,
            执行,
        )->str:
            '读取会话谱系'
            return 查询操作工具.执行会话谱系(上下文,会话标识,执行)

        @上下文.tools.登记(
            名称='session_event_trace',
            描述='读取已授权会话中一个事件的每一次直接替换，以及它与被引用源事件的关系。',
            呈现调用=lambda 会话标识=None,序号=0: 查询呈现工具.呈现事件目标调用('追踪事件',{'session_id':会话标识,'seq':序号}),
        )
        def 追踪事件(
            序号:Annotated[int,线上键('seq'),'目标事件序号。'],
            会话标识:Annotated[str|None,线上键('session_id'),'目标会话 id。省略表示当前会话。']=None,
            *,
            执行,
        )->str:
            '读取事件关系'
            return 查询操作工具.执行事件追踪(上下文,会话标识,序号,执行)

        @上下文.tools.登记(
            名称='session_event_read',
            描述='从已授权会话读取一个完整、未经删节的事件，以及可选的相邻原始事件摘要。',
            呈现调用=lambda 会话标识=None,序号=0,之前=None,之后=None: 查询呈现工具.呈现事件目标调用('读取事件',{'session_id':会话标识,'seq':序号}),
        )
        def 读取事件(
            序号:Annotated[int,线上键('seq'),'目标事件序号。'],
            会话标识:Annotated[str|None,线上键('session_id'),'目标会话 id。省略表示当前会话。']=None,
            之前:Annotated[int|None,线上键('before'),'要摘要的前序原始事件数量。省略表示不要。']=None,
            之后:Annotated[int|None,线上键('after'),'要摘要的后续原始事件数量。省略表示不要。']=None,
            *,
            执行,
        )->str:
            '读取一个完整事件'
            return 查询操作工具.执行事件读取(上下文,会话标识,序号,之前,之后,执行)

        return 搜索会话,搜索事件,追踪会话,追踪事件,读取事件


default=工具_会话查询插件
