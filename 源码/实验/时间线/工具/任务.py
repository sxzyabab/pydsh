'计划、阅读和回复讨论。用户自己的编辑不从这些工具进去'
from __future__ import annotations
from collections.abc import Callable as 可调用
from typing import TYPE_CHECKING as 仅类型检查
import json
from ....内核.工具 import 工具定义工具
from ....基础设施.通用工具 import 当前毫秒
from ..异常 import 时间线错误,时间线持久化不可用,记录无效,时间线失败工具
from ..记录.记录 import 状态表
from ..记录.校验任务 import 任务校验工具
from ..任务.任务 import 任务图工具
from ..任务.回执 import 任务回执工具
from ..任务.进度 import 任务进度工具
from ..任务.优先级 import 任务优先级工具
from .基础 import 工具定义工具
if 仅类型检查:
    from ....依赖.cordis import 上下文
    from ....内核.工具 import 工具执行
    from ..策略.配置 import 实时配置
    from ..存储.存储 import 时间线存储

__all__=['任务工具']


class 任务工具:
    '批量改任务。说明随配置里的写作要求变化，投影时现拼'
    @staticmethod
    def 创建(上下文:上下文,配置:实时配置,存储:时间线存储,渲染:可调用)->object:
        '构造 timeline_tasks 工具定义'
        原文=(
            '修改一棵树里的任务。添加分支时，父任务和子任务放在同一批。'
            '分组的状态和进度由其叶子推导。这一批是原子的，省略的任务和字段保持不变。'
        )

        def 说明提供方()->str:
            '模型可见说明：基础说明后面按配置追加写作要求'
            提示=配置.任务提示.strip()
            if 提示=='':
                return 原文
            return 原文+'\n\n任务写作要求：\n'+提示

        def 元数据(_参数:object,值:dict)->dict:
            '卡片读 receipt，不读给模型的正文'
            return {'timeline':值['receipt']}

        def 呈现(参数:dict)->dict:
            '更新卡片'
            return {
                'card':'generic',
                'title':'更新时间线任务',
                'kind':'other',
                'rawInput':参数.get('tasks'),
            }

        def 执行(参数:dict,执行:工具执行)->dict:
            '整批原子写入。回执只覆盖这次改到的任务'
            if 执行.智能体 is None:
                raise 时间线错误('timeline_tasks 需要一个智能体会话')
            会话=执行.智能体.session
            if not 上下文.sessions.落盘(会话):
                raise 时间线持久化不可用('时间线需要耐久的会话存储')
            原始=[]
            for 项 in 参数['tasks']:
                补丁=dict(项)
                if 'weight' in 补丁:
                    补丁['timeShare']=补丁.pop('weight')
                原始.append(补丁)
            try:
                补丁表=[任务校验工具.校验补丁(项) for 项 in 原始]
            except 记录无效 as 错误:
                raise 时间线错误('tasks：'+str(错误)) from 错误
            指定=None
            if 参数.get('tree') is not None:
                try:
                    指定=任务校验工具.校验树标识(参数['tree'])
                except 记录无效 as 错误:
                    raise 时间线错误('tree：'+str(错误)) from 错误
            盒子={}

            def 写下(状态:dict)->dict|None:
                '同一次调用重试返回已经记下的回执'
                for 调用 in 状态['calls']:
                    if 调用['id']==执行.调用号:
                        盒子['edited']=调用['tree']
                        盒子['receipt']=调用.get('receipt')
                        return None
                目标=指定 if 指定 is not None else 状态['view']['activeTreeId']
                树=None
                for 项 in 状态['view']['trees']:
                    if 项['id']==目标:
                        树=项
                        break
                if 树 is None:
                    if 指定 is None:
                        raise 时间线错误('先用 timeline_tree 开始一棵树')
                    raise 时间线错误('未知的任务树')
                盒子['edited']=树['id']
                时刻=当前毫秒()
                try:
                    任务表=任务图工具.补任务(树['tasks'],补丁表,时刻,配置.任务上限)
                except 记录无效 as 错误:
                    raise 时间线错误(str(错误)) from 错误
                回执=任务回执工具.生成回执(树,任务表,补丁表,时刻)
                盒子['receipt']=回执
                无历史=[]
                for 任务 in 任务表:
                    一条=任务.转字典()
                    一条['history']=[]
                    无历史.append(一条)
                下一树=dict(树)
                下一树['tasks']=无历史
                if 回执 is not None:
                    下一树['lastTaskUpdate']=时刻
                return {
                    'version':1,
                    'sessionId':会话.id,
                    'callId':执行.调用号,
                    'tree':下一树,
                    'receipt':回执,
                }

            存储.追加(会话,'plugin:timeline/tree',写下)
            视图=存储.状态于(会话)['view']
            当前树=None
            for 项 in 视图['trees']:
                if 项['id']==盒子.get('edited'):
                    当前树=项
                    break
            进度=None
            if 当前树 is not None:
                根=任务进度工具.度量全部(当前树['tasks']).获取(None)
                if 根 is not None:
                    进度=根.到摘要字典()
            return {
                'receipt':盒子.get('receipt'),
                'content':json.dumps({
                    'tree':盒子.get('edited'),
                    'progress':进度,
                    'priorities':任务优先级工具.优先任务(视图['trees']),
                },ensure_ascii=False),
            }

        工具=工具定义工具.定义工具({
            'name':'timeline_tasks',
            'description':说明提供方,
            'parameters':任务工具.描述参数(),
            'output':{'schema':工具定义工具.任务输出(),'render':渲染,'presentationMeta':元数据},
            'execute':时间线失败工具.包装(执行),
            'presentCall':呈现,
        })
        return 工具

    @staticmethod
    def 描述参数()->dict:
        '模型可见的任务补丁字段。weight 在执行时改成 timeShare'
        return {
            'tree':{
                'type':'string',
                'description':'已有的树 ID。默认是当前选中的树。这次写入会选中该树。',
            },
            'tasks':{
                'type':'array',
                'required':True,
                'description':'非空的一批。新任务需要 id 和 title；更新需要 id 和有变化的字段。',
                'items':{
                    'type':'object',
                    'additionalProperties':False,
                    'properties':{
                        'id':{
                            'type':'string','required':True,
                            'description':'这棵树内稳定的任务 ID，1 到 80 个字符。示例：check-save。更新时复用它。',
                        },
                        'parent':{
                            'oneOf':[{'type':'string'},{'type':'null'}],
                            'description':'这棵树里的父任务 ID。新的根任务省略它；更新时省略则保持原父任务。用 null 移到根上。',
                        },
                        'title':{'type':'string','description':'新任务必填：1 到 120 个字符。更新时可选。'},
                        'description':{'type':'string','description':'任务范围，最多 320 个字符。'},
                        'status':{
                            'type':'string','enum':list(状态表),
                            'description':'叶子状态。pending 表示未开始，paused 表示推迟，blocked 表示等待依赖，retired 表示从计划中移除。分组请省略 status，除非用 subtree: true 一并退役。',
                        },
                        'done':{
                            'type':'array','items':{'type':'number'},
                            'description':'仅叶子。[completed, total]，且 0 ≤ completed ≤ total、total > 0。若省略 status，这会设为 pending、active 或 done。status 为 done 时完成全部单位。',
                        },
                        'weight':{
                            'type':'number',
                            'description':'同一父任务下的相对工作量，包括顶层任务。分组的 weight 覆盖其全部工作。子任务瓜分这一份额。使用正数，可以是分数。新任务默认为 1。',
                        },
                        'note':{
                            'type':'string',
                            'description':'简短结果或原因，最多 400 个字符。更新已有任务的 status、done、parent 或 weight，或进入 paused、blocked、retired 时必填。',
                        },
                        'details':{
                            'type':'string',
                            'description':'用 2 到 4 句自洽的话说明结果、证据、限制和对目标的影响，最多 4000 个字符。',
                        },
                        'subtree':{
                            'type':'boolean',
                            'description':'status 为 retired 时，一并退役全部后代。其他更新请省略。',
                        },
                    },
                },
            },
        }
