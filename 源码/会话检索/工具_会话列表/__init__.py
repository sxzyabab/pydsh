'只读列出工作区与会话元数据的两个模型工具。分页参数与输出模式是模型可见契约'
from __future__ import annotations
lazy from typing import TYPE_CHECKING as 仅类型检查,Annotated
lazy from collections.abc import Callable as 可调用
lazy import json
lazy from dataclasses import dataclass as 数据类
lazy from datetime import datetime,timezone
lazy from ...内核.工具 import 工具参数错误,线上键
if 仅类型检查:
    from ...依赖.cordis import 上下文
    from ...内核.工具 import 工具执行

__all__=['工具_会话列表插件']

包名='@deepseek-ai/dsh-tool-session-list'

默认每页条数=20#模型不传 limit 时的页大小，属于模型可见模式
最大每页条数=100#允许的最大 limit，属于模型可见模式


class 会话列表工具:
    '围绕会话列表工具的分页解析、时间文本与输出渲染'

    @staticmethod
    def 转iso文本(纪元毫秒:int)->str:
        '纪元毫秒转带毫秒的 ISO 8601 UTC 文本'
        return datetime.fromtimestamp(纪元毫秒/1000,timezone.utc).isoformat(timespec='milliseconds').replace('+00:00','Z')

    @staticmethod
    def 解析分页(入参:dict)->tuple:
        '读任何登记表或持久化数据之前先解析分页'
        限制=入参['limit'] if 'limit' in 入参 else 默认每页条数
        偏移=入参['offset'] if 'offset' in 入参 else 0
        # JSON 的 true 在 Python 里也是 int，要单独拒绝
        if isinstance(限制,bool) or not isinstance(限制,int) or 限制<1 or 限制>最大每页条数:
            raise 工具参数错误([f'limit 必须是 1 到 {最大每页条数} 的整数'])
        if isinstance(偏移,bool) or not isinstance(偏移,int) or 偏移<0:
            raise 工具参数错误(['offset 必须是非负整数'])
        return 限制,偏移

    @staticmethod
    def 渲染json(参数:dict,值:list)->list:
        '输出模式是数组，直接按 JSON 交给模型'
        return [{'type':'text','text':json.dumps(值,ensure_ascii=False,separators=(',',':'))}]

    @staticmethod
    def 允许并发()->bool:
        '只读工具总是并发安全'
        return True


@数据类(frozen=True)
class 工作区页条目:
    '一页工作区里的一条。工具出口再转成模型可见字典'
    标识:str
    标题:str
    路径:str
    创建时刻:object
    最近变更:object

    def 转字典(自身)->dict:
        '写成模型可见的工作区条目'
        return {
            'workspace_id':自身.标识,
            'title':自身.标题,
            'path':自身.路径,
            'created_at':自身.创建时刻,
            'updated_at':自身.最近变更,
        }


@数据类(frozen=True)
class 会话页条目:
    '一页会话里的一条。排序用纪元毫秒，出口再转 ISO 文本'
    会话标识:str
    标题:object
    创建毫秒:int
    更新毫秒:int

    def 转字典(自身)->dict:
        '写成模型可见的会话条目'
        return {
            'session_id':自身.会话标识,
            'title':自身.标题,
            'created_at':会话列表工具.转iso文本(自身.创建毫秒),
            'updated_at':会话列表工具.转iso文本(自身.更新毫秒),
        }


def 列出工作区(上下文:上下文,limit:int|None,offset:int|None)->list:
    '按注册表顺序读一页工作区，空工作区也算'
    限制,偏移=会话列表工具.解析分页({'limit':limit,'offset':offset})
    页=[]
    for 工作区 in 上下文.workspaceRegistry.列出()[偏移:偏移+限制]:
        页.append(工作区页条目(
            工作区.标识,工作区.标题,工作区.路径,工作区.创建时刻,工作区.最近变更,
        ).转字典())
    return 页


def 读取列表摘要(上下文:上下文,会话头:dict)->tuple:
    '活会话直接读投影与查询服务；否则从前代检查点只取标题与列表元数据'
    活会话=上下文.sessions.获取(会话头['id'])
    if 活会话 is not None:
        快照=上下文.sessionProjections.快照(活会话,['title'])
        值表=快照['values']
        标题=值表['title'] if 'title' in 值表 else None
        摘要=上下文.sessionQuery.读取列表元数据(活会话)
        return 标题,摘要['lastPromptAt']
    缓存=上下文.获取服务('sessionProjectionCache')
    if 缓存 is None:
        return None,None
    快照=缓存.缓存快照(会话头,['title','sessionListMetadata'])
    if 快照 is None:
        快照=缓存.缓存前代标题(会话头)
    if 快照 is None:
        return None,None
    值表=快照['values']
    元数据=值表['sessionListMetadata'] if 'sessionListMetadata' in 值表 else None
    标题=值表['title'] if 'title' in 值表 else None
    return 标题,None if 元数据 is None else 元数据['lastPromptAt']


def 会话条目排序键(条目:会话页条目)->tuple:
    '最近提示时刻倒序，相同时按会话 id'
    return (-条目.更新毫秒,条目.会话标识)


def 列出会话(上下文:上下文,workspace_id:str|None,archived:bool|None,limit:int|None,offset:int|None)->list:
    '按最近人类提示时刻倒序列出非子智能体会话，返回一页'
    限制,偏移=会话列表工具.解析分页({'limit':limit,'offset':offset})
    工作区号=workspace_id
    只看归档=archived is True
    if 工作区号 is None:
        会话头列表=[记录.会话头 for 记录 in 上下文.sessionQuery.列出会话()]
    else:
        工作区=上下文.workspaceRegistry[工作区号]
        if 工作区 is None:
            raise 工具参数错误([f'workspace_id {工作区号!r} 未登记；请用 list_workspace 查找工作区'])
        会话头列表=[上下文.workspaceRegistry.读取会话头(会话号) for 会话号 in 工作区.会话标识列]
        会话头列表=[头 for 头 in 会话头列表 if 头 is not None]
    # 子会话和归档状态对不上的不进页；没有提示时刻就用创建时间
    归档集=set(上下文.workspaceRegistry.归档会话标识列)
    条目列表=[]
    for 会话头 in 会话头列表:
        if 'origin' in 会话头 and 会话头['origin']=='subagent':
            continue
        if (会话头['id'] in 归档集)!=只看归档:
            continue
        标题,最近提示时刻=读取列表摘要(上下文,会话头)
        条目列表.append(会话页条目(
            会话头['id'],标题,会话头['createdAt'],
            max(会话头['createdAt'],0 if 最近提示时刻 is None else 最近提示时刻),
        ))
    条目列表.sort(key=会话条目排序键)
    页=[]
    for 条目 in 条目列表[偏移:偏移+限制]:
        页.append(条目.转字典())
    return 页


分页参数={
    'limit':{'type':'integer','description':f'最多返回的条数，从 1 到 {最大每页条数}。默认 {默认每页条数}。'},
    'offset':{'type':'integer','description':'要跳过的匹配条数。默认 0。'},
}

工作区输出模式={
    'type':'array',
    'items':{
        'type':'object',
        'additionalProperties':False,
        'properties':{
            'workspace_id':{'type':'string','required':True},
            'title':{'type':'string','required':True},
            'path':{'type':'string','required':True},
            'created_at':{'type':'string','required':True,'description':'ISO 8601 创建时间。'},
            'updated_at':{'type':'string','required':True,'description':'ISO 8601 更新时间。'},
        },
    },
}

会话输出模式={
    'type':'array',
    'items':{
        'type':'object',
        'additionalProperties':False,
        'properties':{
            'session_id':{'type':'string','required':True},
            'title':{'oneOf':[{'type':'string'},{'type':'null'}],'required':True},
            'created_at':{'type':'string','required':True,'description':'ISO 8601 创建时间。'},
            'updated_at':{'type':'string','required':True,'description':'ISO 8601 最近一次人类提示时间；没有活动元数据时用创建时间。'},
        },
    },
}


def 呈现工作区(条数:int|None,偏移:int|None)->dict:
    '通用只读卡片'
    return {'card':'generic','title':'列出工作区','kind':'read','rawInput':{'limit':条数,'offset':偏移}}


def 呈现会话(工作区标识:str|None,只看归档:bool|None,条数:int|None,偏移:int|None)->dict:
    '通用只读卡片'
    return {'card':'generic','title':'列出会话','kind':'read','rawInput':{'workspace_id':工作区标识,'archived':只看归档,'limit':条数,'offset':偏移}}


class 工具_会话列表插件:
    '登记两个只读工具'
    依赖=['tools','sessions','sessionQuery','workspaceRegistry','sessionProjections']#登记工具、读活会话、查语料、读工作区、读投影

    def __init__(自身,上下文:上下文):
        '记下上下文'
        自身.上下文=上下文

    def 初始化(自身):
        上下文=自身.上下文

        @上下文.tools.登记(
            名称='workspace_list',
            描述='按注册表顺序列出工作区，包括空工作区。返回 ID、标题、路径以及创建和更新时间。',
            渲染=会话列表工具.渲染json,
            呈现调用=呈现工作区,
            可并行=会话列表工具.允许并发,
        )
        def 列工作区(
            条数:Annotated[int|None,线上键('limit'),f'最多返回的条数，从 1 到 {最大每页条数}。默认 {默认每页条数}。']=None,
            偏移:Annotated[int|None,线上键('offset'),'要跳过的匹配条数。默认 0。']=None,
            *,
            执行,
        )->list:
            '执行一次工作区列举'
            return 列出工作区(上下文,条数,偏移)

        @上下文.tools.登记(
            名称='session_list',
            描述='按最近一次人类提示时间列非子智能体会话，新的在前，再按 ID。返回 ID、可用标题，以及 ISO 创建和更新时间。缺少活动元数据时用创建时间；没有标题时为 null。',
            渲染=会话列表工具.渲染json,
            呈现调用=呈现会话,
            可并行=会话列表工具.允许并发,
        )
        def 列会话(
            工作区标识:Annotated[str|None,线上键('workspace_id'),'来自 list_workspace 的工作区 ID。只列出它的成员会话。省略则列出每个工作区里的会话以及所有工作区之外的会话。']=None,
            只看归档:Annotated[bool|None,线上键('archived'),'为 true 时只返回已归档会话，否则只返回未归档会话。默认 false。']=None,
            条数:Annotated[int|None,线上键('limit'),f'最多返回的条数，从 1 到 {最大每页条数}。默认 {默认每页条数}。']=None,
            偏移:Annotated[int|None,线上键('offset'),'要跳过的匹配条数。默认 0。']=None,
            *,
            执行,
        )->list:
            '执行一次会话列举'
            return 列出会话(上下文,工作区标识,只看归档,条数,偏移)

        return 列工作区,列会话

default=工具_会话列表插件
