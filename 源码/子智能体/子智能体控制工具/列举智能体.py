from typing import Literal,NotRequired,TypedDict
from ...内核.工具 import 定义工具

from ..子智能体 import 子智能体错误
from ..子智能体工具 import 工具子智能体错误,作为工具失败

__all__=[
    '列举智能体插件',
    '列举智能体作用域','列举智能体请求','列举智能体规格',
    '列举智能体子体行','列举智能体诊断行','列举智能体条目',
    '解析列举智能体请求','状态于','投影',
]

列举智能体作用域=Literal['children','descendants']

class 列举智能体请求(TypedDict):
    scope:NotRequired[列举智能体作用域]

class 列举智能体规格(TypedDict):
    scope:列举智能体作用域

class 列举智能体子体行(TypedDict):
    kind:Literal['child']
    id:str
    label:str
    status:Literal['running','inactive']
    parent:NotRequired[str]
    depth:NotRequired[int]

class 列举智能体诊断行(TypedDict):
    kind:Literal['diagnostic']
    id:str
    reason:Literal['corrupt','unsupported','unavailable']
    parent:NotRequired[str]
    depth:NotRequired[int]

列举智能体条目=列举智能体子体行|列举智能体诊断行

__all__=[
    '列举智能体插件',
    '列举智能体作用域','列举智能体请求','列举智能体规格',
    '列举智能体子体行','列举智能体诊断行','列举智能体条目',
    '解析列举智能体请求','状态于','投影',
]

def 解析列举智能体请求(请求):
    '把可选模型请求解析成内部必填作用域规格；缺省 scope 为 `children`。请求为 dict'
    if 请求 is None or 'scope' not in 请求 or 请求['scope'] is None:
        return {'scope':'children'}
    return {'scope':请求['scope']}

def 状态于(智能体服务,标识):
    '经活 Agent 注册表报告回合活动：正在跑为 `running`，否则 `inactive`'
    智能体=智能体服务.获取(标识)
    if 智能体 is not None and 智能体.状态=='running':
        return 'running'
    return 'inactive'

def 投影(智能体服务,条目,位置=None):
    '把一行服务条目投影成面向模型的条目，或省略一次性子体。条目与位置为 dict'
    if 位置 is None:
        处={}
    else:
        处={'parent':位置['parentId'],'depth':位置['depth']}
    种类=条目['kind'] if 'kind' in 条目 else 'child'
    if 种类=='diagnostic':
        行={'kind':'diagnostic','id':条目['id'],'reason':条目['reason']}
        行.update(处)
        return 行
    if 条目['mode']!='continuable':
        return None
    行={
        'kind':'child',
        'id':条目['id'],
        'label':条目['label'],
        'status':状态于(智能体服务,条目['id']),
    }
    行.update(处)
    return 行

class 列举智能体插件:
    '登记 `list_agents` 工具'
    依赖=['tools','subagents','agents']

    def __init__(自身,上下文,配置值=None):
        '记下上下文与原始配置'
        自身.上下文=上下文
        自身.配置值=配置值

    def 初始化(自身):
        上下文=自身.上下文
        #渲染和执行都按作用域投影；没有调用方就拒绝
        def 渲染列表(参数,条目列表):
            '按作用域渲染列表文本块；空列表渲染 `(no subagents)`。参数与条目为 dict'
            请求=解析列举智能体请求(参数)
            if len(条目列表)==0:
                正文='（没有子智能体）'
            else:
                行列表=[]
                for 条目 in 条目列表:
                    if 请求['scope']=='descendants':
                        处=' 父='+str(条目['parent'] if 'parent' in 条目 else None)+' 深度='+str(条目['depth'] if 'depth' in 条目 else None)
                    else:
                        处=''
                    if 条目['kind']=='child':
                        行列表.append(str(条目['id'])+' ['+str(条目['status'])+']'+处+' — '+str(条目['label']))
                    else:
                        行列表.append(str(条目['id'])+' [诊断: '+str(条目['reason'])+']'+处)
                正文='\n'.join(行列表)
            return [{'type':'text','text':正文}]
        def 执行列举(参数,执行元数据):
            '按作用域列举可续运行子体或后代树，并投影为面向模型的条目。参数与执行为 dict；父为智能体对象'
            if 执行元数据.智能体 is None:
                raise 工具子智能体错误('list_agents 需要调用方智能体（exec.agent 未定义）','NO_AGENT')
            父智能体=执行元数据.智能体
            请求=解析列举智能体请求(参数)
            作用域=请求['scope']
            信号=None#执行对象不带信号
            try:
                if 作用域=='children':
                    条目列表=上下文.subagents.列出子体(父智能体.id,信号)
                elif 作用域=='descendants':
                    条目列表=上下文.subagents.列出后代(父智能体.id,信号)
                else:
                    raise ValueError('列举智能体的作用域不认识：'+repr(作用域))
            except 子智能体错误 as 错误:
                作为工具失败(错误)
            结果=[]
            for 条目 in 条目列表:
                if 作用域=='descendants':
                    投影行=投影(上下文.agents,条目,条目)
                else:
                    投影行=投影(上下文.agents,条目)
                if 投影行 is not None:
                    结果.append(投影行)
            return 结果

        #登记 list_agents。descendants 才带父和深度
        上下文.tools.登记(定义工具({
            'name':'list_agents',
            'description':(
                '按持久 id 和标签列出你可续跑的后台子智能体。用它回忆你启动了哪些，'
                +'不要用来轮询完成——某个结束时会通知你。状态来自活动'
                +'注册表：running 表示该智能体此刻正在工作；inactive 表示没有回合在执行，无论'
                +'子体已加载还是必须恢复。inactive 不表示任务完成、成功、失败，'
                +'也不表示在等待其他智能体。`send_message` 会在最近的步边界引导正在运行的子体，'
                +'或为 inactive 子体开始或恢复一个回合，直接子体在任何状态下都仍是 `send_message` '
                +'的候选。这份快照不是投递'
                +'承诺——`send_message` 做权威检查，仍可能失败。读不到的子体'
                +'只在 `descendants` 作用域里作为诊断报告。作用域 `descendants` '
                +'按稳定的前序走完你下方的整棵树，并为每条标上其持久直接父'
                +'会话 id 与深度。你只能对深度为 1 的条目使用 `send_message`；更深的条目只是'
                +'`interrupt_agent` 的候选。'
            ),
            'parameters':{
                'scope':{
                    'type':'string',
                    'enum':['children','descendants'],
                    'description':'children（默认）只列直接子体；descendants 走完你下方的整棵树。',
                },
            },
            'output':{
                'schema':{
                    'type':'array',
                    'items':{
                        'oneOf':[
                            {
                                'type':'object',
                                'additionalProperties':False,
                                'properties':{
                                    'kind':{'type':'string','required':True,'enum':['child']},
                                    'id':{'type':'string','required':True},
                                    'label':{'type':'string','required':True},
                                    'status':{'type':'string','required':True,'enum':['running','inactive']},
                                    'parent':{'type':'string'},
                                    'depth':{'type':'number'},
                                },
                            },
                            {
                                'type':'object',
                                'additionalProperties':False,
                                'properties':{
                                    'kind':{'type':'string','required':True,'enum':['diagnostic']},
                                    'id':{'type':'string','required':True},
                                    'reason':{'type':'string','required':True,'enum':['corrupt','unsupported','unavailable']},
                                    'parent':{'type':'string'},
                                    'depth':{'type':'number'},
                                },
                            },
                        ],
                    },
                },
                'render':渲染列表,
            },
            'execute':执行列举,
        }))

default=列举智能体插件
