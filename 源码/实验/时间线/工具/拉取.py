'计划、阅读和回复讨论。用户自己的编辑不从这些工具进去'
from __future__ import annotations
from collections.abc import Callable as 可调用
from typing import TYPE_CHECKING as 仅类型检查
import json
from ....内核.工具 import 工具定义工具
from ..异常 import 时间线错误,记录无效,时间线失败工具
from ..记录.校验任务 import 任务校验工具
from .基础 import 工具定义工具
from .可读 import 可读视图工具
if 仅类型检查:
    from ....内核.工具 import 工具执行
    from ..策略.配置 import 实时配置
    from ..存储.存储 import 时间线存储

__all__=['拉取工具']


class 拉取工具:
    '关闭目标前查看剩余工作。暂停的叶子只计数，不建议'
    @staticmethod
    def 创建(配置:实时配置,存储:时间线存储,渲染:可调用)->object:
        '构造 timeline_pull 工具定义'
        def 呈现(_参数:object)->dict:
            '读取类卡片'
            return {'card':'generic','title':'查看下一项工作','kind':'read'}

        def 执行(参数:dict,执行:工具执行)->dict:
            '不改选中的树'
            if 执行.智能体 is None:
                raise 时间线错误('timeline_pull 需要一个智能体会话')
            视图=存储.状态于(执行.智能体.session)['view']
            if 参数.get('tree') is None:
                标识=视图['activeTreeId']
            else:
                try:
                    标识=任务校验工具.校验树标识(参数['tree'])
                except 记录无效 as 错误:
                    raise 时间线错误('tree：'+str(错误)) from 错误
            树=None
            for 项 in 视图['trees']:
                if 项['id']==标识:
                    树=项
                    break
            if 参数.get('tree') is not None and 树 is None:
                raise 时间线错误('未知的任务树')
            默认上限=min(12,配置.任务上限)
            限制=参数['limit'] if 参数.get('limit') is not None else 默认上限
            if isinstance(限制,bool) or not isinstance(限制,int) or 限制<1 or 限制>配置.任务上限:
                raise 时间线错误('limit 必须是 1 到 '+str(配置.任务上限)+' 的整数')
            可读=None if 树 is None else 可读视图工具.可读树(树)
            叶子=[]
            if 可读 is not None:
                for 任务 in 可读['tasks']:
                    if 任务['kind']=='leaf' and 任务['status']!='retired':
                        叶子.append(任务)
            计数={'active':0,'pending':0,'blocked':0,'paused':0,'done':0}
            for 任务 in 叶子:
                计数[任务['status']]+=1
            工作=[任务 for 任务 in 叶子 if 任务['status'] in ('active','pending')]
            阻塞=[任务 for 任务 in 叶子 if 任务['status']=='blocked']
            候选=阻塞 if len(工作)==0 else 工作
            候选=sorted(候选,key=拉取工具.拉取顺序)
            if len(工作)>0:
                下一类='work'
            elif len(阻塞)>0:
                下一类='recheck-blocked'
            elif 计数['paused']>0:
                下一类='paused'
            elif len(叶子)>0:
                下一类='done'
            else:
                下一类='plan'
            树摘要=None
            if 可读 is not None:
                树摘要={'id':可读['id'],'title':可读['title'],'progress':可读['progress']}
            内容={
                'tree':树摘要,
                'next':下一类,
                'counts':计数,
                'tasks':[拉取工具.拉取行(任务) for 任务 in 候选[:限制]],
                'total':len(候选),
                'hasMore':len(候选)>限制,
            }
            if 视图['error'] is not None:
                内容['error']=视图['error']
            return {'content':json.dumps(内容,ensure_ascii=False)}

        return 工具定义工具.定义工具({
            'name':'timeline_pull',
            'description':(
                '在结束当前目标之前查看还剩什么。按优先级返回 active '
                '或 pending 的叶子；若没有可执行的，则返回 blocked 的叶子。'
                'paused 的叶子会计数，但从不建议。'
            ),
            'parameters':{
                'tree':{
                    'type':'string',
                    'description':'当前目标的已有树；默认是选中的树。不会选中它。',
                },
                'limit':{
                    'type':'integer',
                    'description':'建议数量上限。hasMore 表示同一类别里还有更多候选。',
                },
            },
            'output':{'schema':工具定义工具.文本输出(),'render':渲染},
            'execute':时间线失败工具.包装(执行),
            'presentCall':呈现,
        })

    @staticmethod
    def 拉取顺序(任务:dict)->tuple:
        '优先级在前，同优先级时进行中的靠前'
        优先级=任务['effectivePriority'] or 'P4'
        进行=0 if 任务['status']=='active' else 1
        return (优先级,进行)

    @staticmethod
    def 拉取行(任务:dict)->dict:
        '建议列表只留模型下一步要用的字段'
        return {
            'id':任务['id'],
            'parent':任务['parent'],
            'title':任务['title'],
            'status':任务['status'],
            'done':任务['done'],
            'note':任务['note'],
            'priority':任务['effectivePriority'],
        }
