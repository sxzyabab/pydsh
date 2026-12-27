'计划、阅读和回复讨论。用户自己的编辑不从这些工具进去'
from __future__ import annotations
from typing import TYPE_CHECKING as 仅类型检查,Annotated
import hashlib,json
from ....基础设施.通用工具 import 当前毫秒
from ....内核.工具 import 线上键
from ..异常 import 时间线错误,时间线持久化不可用,记录无效
from ..记录.记录 import 记录工具
from ..记录.校验任务 import 任务校验工具
from .基础 import 文本输出
from .可读 import 可读视图工具
from .任务 import 登记任务工具
from .拉取 import 登记拉取工具
from .阅读 import 登记阅读工具
from .回复 import 登记回复工具
if 仅类型检查:
    from ....依赖.cordis import 上下文
    from ..策略.配置 import 实时配置
    from ..存储.存储 import 时间线存储

__all__=['计划工具']


class 计划工具:
    '登记五件计划工具。任务说明会带上当前的写作要求'
    @staticmethod
    def 安装(上下文:上下文,配置:实时配置,存储:时间线存储):
        '登记五件计划工具。任务说明会带上当前的写作要求'
        def 渲染(_参数:object,值:文本输出)->list:
            '工具结果给模型的是一段文本'
            return [{'type':'text','text':值.内容}]

        def 呈现树(动作:str,标识:str|None,标题:str|None,说明:str|None)->dict:
            '树工具的卡片标题'
            原始=标题 if 标题 is not None else 标识
            return {
                'card':'generic',
                'title':'时间线任务树',
                'kind':'other',
                'rawInput':原始,
            }

        @上下文.tools.登记(
            名称='timeline_tree',
            描述='开始并选中一棵新任务树，或为当前目标选中一棵已有的树。用 timeline_tasks 添加或编辑任务。',
            渲染=渲染,
            呈现调用=呈现树,
        )
        def 任务树(
            动作:Annotated[str,线上键('action'),'start 开始新树，select 选中已有树。'],
            标识:Annotated[str|None,线上键('id'),'已有的树 ID。select 必填。宿主在 start 时分配 ID。']=None,
            标题:Annotated[str|None,线上键('title'),'仅用于 start。必填的简短目标标签，通常 2 到 5 个词，最多 120 个字符。']=None,
            说明:Annotated[str|None,线上键('description'),'仅用于 start。可选目的，最多 320 个字符。']=None,
            *,
            执行,
        )->文本输出:
            '新建或选中一棵树。新标识由宿主分配'
            if 执行.智能体 is None:
                raise 时间线错误('timeline_tree 需要一个智能体会话')
            会话=执行.智能体.session
            if not 上下文.sessions.落盘(会话):
                raise 时间线持久化不可用('时间线需要耐久的会话存储')
            if 动作=='start':
                if isinstance(标识,str) and 标识.strip()!='':
                    raise 时间线错误('新树的标识由宿主分配')
                收标题=可读视图工具.参数文本(标题,1,120,'title')
                收说明=可读视图工具.参数文本(说明 or '',0,320,'description')
                树标识=任务校验工具.校验树标识(记录工具.新建标识('tree',hashlib.sha256(执行.调用号.encode('utf-8')).hexdigest()))

                def 写下(状态:dict)->dict|None:
                    '同一次调用重试不再建第二棵'
                    for 调用 in 状态['calls']:
                        if 调用['id']==执行.调用号:
                            return None
                    已有=any(树['id']==树标识 for 树 in 状态['view']['trees'])
                    if not 已有 and len(状态['view']['trees'])>=配置.树上限:
                        raise 时间线错误('最多 '+str(配置.树上限)+' 棵任务树')
                    if 已有:
                        return None
                    return {
                        'version':1,
                        'sessionId':会话.id,
                        'callId':执行.调用号,
                        'tree':{
                            'id':树标识,
                            'title':收标题,
                            'description':收说明,
                            'tasks':[],
                            'createdAt':当前毫秒(),
                        },
                    }

                存储.追加(会话,'plugin:timeline/tree',写下)
            else:
                if 标题 is not None or 说明 is not None:
                    raise 时间线错误('选择只接受标识')
                try:
                    树标识=任务校验工具.校验树标识(标识)
                except 记录无效 as 错误:
                    raise 时间线错误('id：'+str(错误)) from 错误

                def 选中(状态:dict)->dict|None:
                    '同一次调用不重复选'
                    for 调用 in 状态['calls']:
                        if 调用['id']==执行.调用号:
                            return None
                    if not any(树['id']==树标识 for 树 in 状态['view']['trees']):
                        raise 时间线错误('未知的任务树')
                    return {
                        'version':1,
                        'sessionId':会话.id,
                        'callId':执行.调用号,
                        'treeId':树标识,
                    }

                存储.追加(会话,'plugin:timeline/select',选中)
            视图=存储.状态于(会话)['view']
            return 文本输出(json.dumps({
                'activeTree':视图['activeTreeId'],
                'trees':[{'id':树['id'],'title':树['title']} for 树 in 视图['trees']],
            },ensure_ascii=False))

        return (
            任务树,
            登记任务工具(上下文,配置,存储,渲染),
            登记拉取工具(上下文,配置,存储,渲染),
            登记阅读工具(上下文,存储,渲染),
            登记回复工具(上下文,存储,渲染),
        )
