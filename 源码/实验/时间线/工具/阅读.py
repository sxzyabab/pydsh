'计划、阅读和回复讨论。用户自己的编辑不从这些工具进去'
from __future__ import annotations
from collections.abc import Callable as 可调用
from typing import TYPE_CHECKING as 仅类型检查
import json
from ....内核.工具 import 工具定义工具
from ..异常 import 时间线错误,时间线失败工具
from ..记录.记录 import 状态表
from .基础 import 工具定义工具
from .可读 import 可读视图工具
编码=json.dumps
if 仅类型检查:
    from ....内核.工具 import 工具执行
    from ..存储.存储 import 时间线存储
    from ..记录.校验批注 import 时间线批注

__all__=['阅读工具']


class 阅读工具:
    '读计划、讨论和最近三份报告。按标识读时不能再带别的过滤'
    @staticmethod
    def 创建(存储:时间线存储,渲染:可调用)->object:
        '构造 timeline_read 工具定义'
        def 呈现(_参数:object)->dict:
            '读取类卡片'
            return {'card':'generic','title':'阅读时间线','kind':'read'}

        def 执行(参数:dict,执行:工具执行)->dict:
            '不写会话'
            if 执行.智能体 is None:
                raise 时间线错误('timeline_read 需要一个智能体会话')
            视图=存储.状态于(执行.智能体.session)['view']
            if 参数.get('annotation') is not None or 参数.get('report') is not None:
                return {'content':json.dumps(阅读工具.读一份(视图,参数),ensure_ascii=False)}
            目标=参数.get('tree') if 参数.get('tree') is not None else 视图['activeTreeId']
            树=None
            for 项 in 视图['trees']:
                if 项['id']==目标:
                    树=项
                    break
            if 参数.get('tree') is not None and 树 is None:
                raise 时间线错误('未知的任务树')
            可读=None if 树 is None else 可读视图工具.可读树(树)
            if 参数.get('status') is not None or 参数.get('limit') is not None:
                if 参数.get('task') is not None:
                    raise 时间线错误('task 和状态查询不能一起用')
                return {'content':json.dumps(阅读工具.按状态(视图,树,可读,参数),ensure_ascii=False)}
            任务=None
            if 参数.get('task') is not None:
                if 可读 is not None:
                    for 项 in 可读['tasks']:
                        if 项['id']==参数['task']:
                            任务=项
                            break
                if 任务 is None:
                    raise 时间线错误('未知的任务')
            if 任务 is None:
                树值=可读
            else:
                树值={'id':None if 树 is None else 树['id'],'title':None if 树 is None else 树['title'],'progress':None if 可读 is None else 可读['progress']}
            内容={
                'tree':树值,
                'trees':[{'id':项['id'],'title':项['title']} for 项 in 视图['trees']],
                'reports':{
                    'total':len(视图['reports']),
                    'recent':[项.转字典() for 项 in 视图['reports'][-3:]],
                },
                'annotations':[项.转字典() for 项 in 阅读工具.相关讨论(视图,树,参数.get('task'))],
                'error':视图['error'],
            }
            if 任务 is not None:
                内容['task']=任务
            return {'content':编码(内容,ensure_ascii=False)}

        return 工具定义工具.定义工具({
            'name':'timeline_read',
            'description':(
                '阅读选中的计划、它的讨论，以及最多三份最近的报告。'
                '按 task 筛选以看详情，或按 status 得到简短的叶子列表。'
                '单独使用 report 或 annotation，按 ID 阅读一份报告或一条讨论。'
            ),
            'parameters':{
                'tree':{'type':'string','description':'可选的已有树 ID，只查看，不选中它。'},
                'task':{'type':'string','description':'该树中的任务 ID。连同计划和报告概览返回它的详情、度量和讨论。'},
                'report':{'type':'string','description':'查看一份已保存的报告及其讨论。'},
                'annotation':{'type':'string','description':'已保存的讨论或暂停/继续请求 ID；单独使用。'},
                'status':{
                    'type':'string',
                    'enum':['unfinished',*状态表],
                    'description':'叶子筛选；unfinished 包括 pending、active、paused 和 blocked。不能与 task 同时使用。',
                },
                'limit':{'type':'integer','description':'状态查询中的叶子上限，1 到 50。默认 12。单独使用时筛选未完成的叶子。'},
            },
            'output':{'schema':工具定义工具.文本输出(),'render':渲染},
            'execute':时间线失败工具.包装(执行),
            'presentCall':呈现,
        })

    @staticmethod
    def 读一份(视图:dict,参数:dict)->dict:
        '按讨论或报告标识读。不能再带树、任务、状态或条数'
        for 键 in ('tree','task','status','limit'):
            if 参数.get(键) is not None:
                raise 时间线错误('读一份报告或讨论时不要带其他过滤')
        if 参数.get('annotation') is not None and 参数.get('report') is not None:
            raise 时间线错误('读一份报告或讨论时不要带其他过滤')
        if 参数.get('annotation') is not None:
            批注=None
            for 项 in 视图['annotations']:
                if 项.标识==参数['annotation']:
                    批注=项
                    break
            if 批注 is None:
                raise 时间线错误('未知的用户讨论')
            上下文=阅读工具.讨论上下文(视图,批注)
            if 批注.目标.种类=='report' and 上下文 is not None:
                上下文=上下文.转字典()
            return {'annotation':批注.转字典(),'context':上下文}
        报告=None
        for 项 in 视图['reports']:
            if 项.标识==参数['report']:
                报告=项
                break
        if 报告 is None:
            raise 时间线错误('未知的时间线报告')
        讨论=[]
        for 项 in 视图['annotations']:
            目标=项.目标
            if 目标.种类=='report' and 目标.报告==报告.标识:
                讨论.append(项.转字典())
        return {'report':报告.转字典(),'annotations':讨论}

    @staticmethod
    def 讨论上下文(视图:dict,批注:时间线批注)->object:
        '讨论旁边带上它指向的树、任务或报告'
        目标=批注.目标
        if 目标.种类=='report':
            for 报告 in 视图['reports']:
                if 报告.标识==目标.报告:
                    return 报告
            return None
        树=None
        for 项 in 视图['trees']:
            if 项['id']==目标.树:
                树=项
                break
        if 树 is None:
            return None
        可读=可读视图工具.可读树(树)
        if 目标.种类=='tree':
            return 可读
        for 任务 in 可读['tasks']:
            if 任务['id']==目标.任务:
                return 任务
        return None

    @staticmethod
    def 按状态(视图:dict,树:dict|None,可读:dict|None,参数:dict)->dict:
        '叶子过滤。没写状态时，单独的 limit 也按未完成'
        状态=参数['status'] if 参数.get('status') is not None else 'unfinished'
        限制=参数['limit'] if 参数.get('limit') is not None else 12
        if isinstance(限制,bool) or not isinstance(限制,int) or 限制<1 or 限制>50:
            raise 时间线错误('limit 必须是 1 到 50 的整数')
        任务表=[]
        if 可读 is not None:
            for 任务 in 可读['tasks']:
                if 任务['kind']!='leaf':
                    continue
                if 状态=='unfinished':
                    if 任务['status'] not in ('done','retired'):
                        任务表.append(任务)
                elif 任务['status']==状态:
                    任务表.append(任务)
        任务表.sort(key=阅读工具.有效优先级键)
        行表=[]
        for 任务 in 任务表[:限制]:
            行表.append({
                'id':任务['id'],
                'parent':任务['parent'],
                'title':任务['title'],
                'status':任务['status'],
                'done':任务['done'],
                'note':任务['note'],
                'priority':任务['priority'],
                'effectivePriority':任务['effectivePriority'],
                'openAnnotations':阅读工具.未回复数(视图,树,任务['id']),
            })
        树摘要=None
        if 可读 is not None:
            树摘要={'id':可读['id'],'title':可读['title'],'progress':可读['progress']}
        return {
            'tree':树摘要,
            'tasks':行表,
            'total':len(任务表),
            'hasMore':len(任务表)>限制,
        }

    @staticmethod
    def 有效优先级键(任务:dict)->str:
        '没有优先级的叶子排在明确优先级后面'
        优先级=任务['effectivePriority']
        if 优先级 is None:
            return 'P4'
        return 优先级

    @staticmethod
    def 未回复数(视图:dict,树:dict|None,任务标识:str)->int:
        '这条任务上还没有回复的讨论条数'
        if 树 is None:
            return 0
        数量=0
        for 项 in 视图['annotations']:
            目标=项.目标
            if 项.回复 is not None:
                continue
            if 目标.种类=='task' and 目标.树==树['id'] and 目标.任务==任务标识:
                数量+=1
        return 数量

    @staticmethod
    def 相关讨论(视图:dict,树:dict|None,任务标识:str|None)->list:
        '树或任务上的讨论。报告讨论不在这里'
        if 树 is None:
            return []
        结果=[]
        for 项 in 视图['annotations']:
            目标=项.目标
            if 目标.种类=='report' or 目标.树!=树['id']:
                continue
            if 任务标识 is None or (目标.种类=='task' and 目标.任务==任务标识):
                结果.append(项)
        return 结果
