'计划、阅读和回复讨论。用户自己的编辑不从这些工具进去'
import json
from ....内核.工具 import 定义工具
from ..异常 import 时间线错误,记录无效,包成工具失败
from ..记录.校验任务 import 校验树标识
from .基础 import _文本输出
from .可读 import _可读树

编码=json.dumps


def _拉取工具(配置,存储,渲染):
    '关闭目标前看还剩什么。暂停的叶子只计数，不建议'
    def 呈现(_参数):
        '读取类卡片'
        return {'card':'generic','title':'查看下一项工作','kind':'read'}

    def 执行(参数,执行):
        '不改选中的树'
        #没有指定树就用当前选中的，指定了却找不到就失败
        if 执行.智能体 is None:
            raise 时间线错误('timeline_pull 需要一个智能体会话')
        视图=存储.状态于(执行.智能体.session)['view']
        if 参数.get('tree') is None:
            标识=视图['activeTreeId']
        else:
            try:
                标识=校验树标识(参数['tree'])
            except 记录无效 as 错误:
                raise 时间线错误('tree：'+str(错误)) from 错误
        树=None
        for 项 in 视图['trees']:
            if 项['id']==标识:
                树=项
                break
        if 参数.get('tree') is not None and 树 is None:
            raise 时间线错误('未知的任务树')
        #limit 缺省不超过 12，也不能超过配置里的任务上限
        默认上限=min(12,配置.任务上限)
        限制=参数['limit'] if 参数.get('limit') is not None else 默认上限
        if isinstance(限制,bool) or not isinstance(限制,int) or 限制<1 or 限制>配置.任务上限:
            raise 时间线错误('limit 必须是 1 到 '+str(配置.任务上限)+' 的整数')
        #叶子按状态计数；有可做的先给工作，否则复查阻塞
        可读=None if 树 is None else _可读树(树)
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
        候选=sorted(候选,key=_拉取顺序)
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
        #摘要、建议行和还有没有更多一起编码成正文
        树摘要=None
        if 可读 is not None:
            树摘要={'id':可读['id'],'title':可读['title'],'progress':可读['progress']}
        内容={
            'tree':树摘要,
            'next':下一类,
            'counts':计数,
            'tasks':[_拉取行(任务) for 任务 in 候选[:限制]],
            'total':len(候选),
            'hasMore':len(候选)>限制,
        }
        if 视图['error'] is not None:
            内容['error']=视图['error']
        return {'content':编码(内容,ensure_ascii=False)}

    return 定义工具({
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
        'output':{'schema':_文本输出(),'render':渲染},
        'execute':包成工具失败(执行),
        'presentCall':呈现,
    })


def _拉取顺序(任务):
    '优先级在前，同优先级时进行中的靠前'
    优先级=任务['effectivePriority'] or 'P4'
    进行=0 if 任务['status']=='active' else 1
    return (优先级,进行)


def _拉取行(任务):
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
