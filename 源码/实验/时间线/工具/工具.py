'计划、阅读和回复讨论。用户自己的编辑不从这些工具进去'
import hashlib,json
from ....内核.工具 import 定义工具
from ....基础设施.通用工具 import 当前毫秒
from ..异常 import 时间线错误,时间线持久化不可用,包成工具失败,记录无效
from ..记录.记录 import 新建标识
from ..记录.校验任务 import 校验树标识
from .基础 import _登记,_文本输出
from .可读 import _参数文本
from .任务 import _任务工具
from .拉取 import _拉取工具
from .阅读 import _阅读工具
from .回复 import _回复工具

__all__=['安装工具']

编码=json.dumps
摘要=hashlib.sha256


def 安装工具(上下文,配置,存储):
    '登记五件计划工具。任务说明会带上当前的写作要求'
    def 渲染(_参数,值):
        '工具结果给模型的是一段文本'
        return [{'type':'text','text':值['content']}]

    def 呈现树(参数):
        '树工具的卡片标题'
        原始=参数.get('title')
        if 原始 is None:
            原始=参数.get('id')
        return {
            'card':'generic',
            'title':'时间线任务树',
            'kind':'other',
            'rawInput':原始,
        }

    def 执行树(参数,执行):
        '新建或选中一棵树。新标识由宿主分配'
        if 执行.智能体 is None:
            raise 时间线错误('timeline_tree 需要一个智能体会话')
        会话=执行.智能体.session
        if not 上下文.sessions.落盘(会话):
            raise 时间线持久化不可用('时间线需要耐久的会话存储')
        if 参数['action']=='start':
            if isinstance(参数.get('id'),str) and 参数['id'].strip()!='':
                raise 时间线错误('新树的标识由宿主分配')
            标题=_参数文本(参数.get('title'),1,120,'title')
            说明=_参数文本(参数.get('description') or '',0,320,'description')
            标识=校验树标识(新建标识('tree',摘要(执行.调用号.encode('utf-8')).hexdigest()))

            def 写下(状态):
                '同一次调用重试不再建第二棵'
                for 调用 in 状态['calls']:
                    if 调用['id']==执行.调用号:
                        return None
                已有=any(树['id']==标识 for 树 in 状态['view']['trees'])
                if not 已有 and len(状态['view']['trees'])>=配置.树上限:
                    raise 时间线错误('最多 '+str(配置.树上限)+' 棵任务树')
                if 已有:
                    return None
                return {
                    'version':1,
                    'sessionId':会话.id,
                    'callId':执行.调用号,
                    'tree':{
                        'id':标识,
                        'title':标题,
                        'description':说明,
                        'tasks':[],
                        'createdAt':当前毫秒(),
                    },
                }

            存储.追加(会话,'plugin:timeline/tree',写下)
        else:
            if 'title' in 参数 or 'description' in 参数:
                raise 时间线错误('选择只接受标识')
            try:
                标识=校验树标识(参数.get('id'))
            except 记录无效 as 错误:
                raise 时间线错误('id：'+str(错误)) from 错误

            def 选中(状态):
                '同一次调用不重复选'
                for 调用 in 状态['calls']:
                    if 调用['id']==执行.调用号:
                        return None
                if not any(树['id']==标识 for 树 in 状态['view']['trees']):
                    raise 时间线错误('未知的任务树')
                return {
                    'version':1,
                    'sessionId':会话.id,
                    'callId':执行.调用号,
                    'treeId':标识,
                }

            存储.追加(会话,'plugin:timeline/select',选中)
        视图=存储.状态于(会话)['view']
        return {'content':编码({
            'activeTree':视图['activeTreeId'],
            'trees':[{'id':树['id'],'title':树['title']} for 树 in 视图['trees']],
        },ensure_ascii=False)}

    #树工具先挂上，结果渲染和卡片标题都在这次登记里
    上下文.副作用(_登记(
        上下文,定义工具({
            'name':'timeline_tree',
            'description':(
                '开始并选中一棵新任务树，或为当前目标选中一棵已有的树。'
                '用 timeline_tasks 添加或编辑任务。'
            ),
            'parameters':{
                'action':{'type':'string','required':True,'enum':['start','select']},
                'id':{
                    'type':'string',
                    'description':'已有的树 ID。select 必填。宿主在 start 时分配 ID。',
                },
                'title':{
                    'type':'string',
                    'description':'仅用于 start。必填的简短目标标签，通常 2 到 5 个词，最多 120 个字符。',
                },
                'description':{
                    'type':'string',
                    'description':'仅用于 start。可选目的，最多 320 个字符。',
                },
            },
            'output':{'schema':_文本输出(),'render':渲染},
            'execute':包成工具失败(执行树),
            'presentCall':呈现树,
        }),
    ),'timeline: tree tool')
    #任务、拉取、阅读和回复共用同一套结果渲染
    任务工具=_任务工具(上下文,配置,存储,渲染)
    上下文.副作用(_登记(上下文,任务工具),'timeline: task tool')
    上下文.副作用(_登记(上下文,_拉取工具(配置,存储,渲染)),'timeline: pull tool')
    上下文.副作用(_登记(上下文,_阅读工具(存储,渲染)),'timeline: read tool')
    上下文.副作用(_登记(上下文,_回复工具(上下文,存储,渲染)),'timeline: annotation reply tool')
