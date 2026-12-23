from __future__ import annotations
import json
from dataclasses import dataclass as 数据类
from typing import TYPE_CHECKING as 仅类型检查
from ...内核.工具 import 工具定义工具
from ...会话.会话投影 import 投影定义
from . import 异常,类型
from .异常 import 待办错误
from .类型 import 待办条目,待办状态
if 仅类型检查:
    from ...依赖.cordis import 上下文
    from ...内核.工具 import 工具执行
    from ...内核.会话 import 会话事件
__all__=['配置','待办配置','待办政策','待办条目','待办状态','待办错误','异常','类型','工具_待办插件']

@数据类
class 待办政策:
    '一次加载后的并行政策'
    是否允许并行:bool

class 待办配置:
    '加载器配置。allowParallelInProgress 必填，没有默认政策'
    def 校验数据(自身,数据:dict)->待办政策:
        '非对象、缺字段或非布尔时拒绝。生效结果只留并行政策'
        if type(数据) is not dict:
            raise 待办错误('待办配置必须是对象')
        if 'allowParallelInProgress' not in 数据:
            raise 待办错误('待办配置必须给出 allowParallelInProgress')
        是否允许并行=数据['allowParallelInProgress']
        if type(是否允许并行) is not bool:
            raise 待办错误(f'allowParallelInProgress 必须是布尔，实际是 {是否允许并行!r}')
        return 待办政策(是否允许并行)

配置=待办配置()

#下面四段是模型可见描述，原文照写。只有政策句随配置变化
描述头=(
    '记录并更新任务清单，用来规划多步工作并展示进度；琐碎的'
    '单步任务则跳过。动手前为每个具体步骤添加一条待办。'
)
描述并行='只要工作尚未完成，就把正在做的待办保持为 `in_progress`，仅当工作并行进行时才同时标多条。'
描述单活='只要工作尚未完成，就恰好保持一条待办为 `in_progress`。'
描述尾='一旦完成，立即把该待办标为 `completed`。'
待办参数={
    'todos':{
        'type':'array',
        'required':True,
        'description':'完整任务清单，替换此前的任何清单。',
        'items':{
            'type':'object',
            'additionalProperties':False,#日志里的快照必须等于模型以为自己写下的条目
            'properties':{
                'content':{'type':'string','required':True,'description':'任务内容——一行简短的祈使句。'},
                'status':{
                    'type':'string',
                    'required':True,
                    'enum':待办状态,
                    'description':'pending（未开始）| in_progress（正在做）| completed（已完成）。',
                },
            },
        },
    },
}
待办输出模式={
    'type':'object',
    'additionalProperties':False,
    'properties':{
        'todos':{
            'type':'array',
            'required':True,
            'items':{
                'type':'object',
                'additionalProperties':False,
                'properties':{
                    'content':{'type':'string','required':True},
                    'status':{'type':'string','required':True,'enum':待办状态},
                },
            },
        },
        'counts':{
            'type':'object',
            'additionalProperties':False,
            'required':True,
            'properties':{
                'pending':{'type':'integer','required':True},
                'inProgress':{'type':'integer','required':True},
                'completed':{'type':'integer','required':True},
            },
        },
    },
}

def 转待办列表(原始列表:list,是否允许并行:bool)->list:
    '修剪后非空且互异的 content；未开并行时至多一条 in_progress。状态枚举已由参数模式拒绝'
    待办列表=[]
    见过的内容=set()
    进行中条数=0
    for 原始条目 in 原始列表:
        内容=原始条目['content'].strip()
        if 内容=='':
            raise 待办错误('待办条目非法：`content` 必须是非空字符串')
        if 内容 in 见过的内容:
            内容引文=json.dumps(内容,ensure_ascii=False,separators=(',',':'),allow_nan=False)
            raise 待办错误(f'待办条目非法：content 重复 {内容引文}')
        见过的内容.add(内容)
        条目状态=原始条目['status']
        if 条目状态=='in_progress':
            进行中条数+=1
        待办列表.append(待办条目(内容,条目状态))
    if (not 是否允许并行) and 进行中条数>1:
        raise 待办错误(f'待办条目非法：至多一条 in_progress（实际 {进行中条数} 条）')
    return 待办列表

def 待办初始(会话头:dict):
    '登记表会传入会话头。写入前没有清单'
    return None

def 待办折叠(清单:list|None,事件:会话事件)->list|None:
    '最新 todo/write 整表胜出；下一次 turn/start 清空；其余事件保持同一引用'
    事件类型=事件.类型
    if 事件类型=='todo/write':
        return 事件.数据['todos']
    if 事件类型=='turn/start':
        return None
    return 清单

def 待办视图(清单:list|None)->list|None:
    '视图与折叠后的清单是同一值'
    return 清单

待办投影=投影定义('todos',2,None,待办初始,待办折叠,待办视图)

def 渲染计数(参数:dict,结果:dict)->list:
    '模型看到三态计数，不看到整表正文。参数不参与文案'
    计数=结果['counts']
    文本=f"已更新待办清单：{计数['pending']} 条未开始，{计数['inProgress']} 条进行中，{计数['completed']} 条已完成。"
    return [{'type':'text','text':文本}]

def 呈现调用(参数:dict)->dict:
    '通用卡片。原始输入是这次提交的整表'
    return {'card':'generic','title':'更新待办清单','kind':'other','rawInput':参数['todos']}

class 工具_待办插件:
    '登记 todos 投影，并在 tools 上登记 todo_write'
    依赖=['tools','sessionProjections']
    Config=配置

    def __init__(自身,上下文:上下文,配置值:待办政策|None=None):
        '记下上下文与原始配置'
        自身.上下文=上下文
        自身.配置值=配置值

    def 初始化(自身):
        上下文=自身.上下文
        配置值=自身.配置值
        是否允许并行=配置值.是否允许并行
        上下文.sessionProjections.登记(待办投影)
        政策句=描述并行 if 是否允许并行 else 描述单活

        def 执行(参数:dict,执行上下文:工具执行)->dict:
            '校验后把整表写入调用方智能体的会话。清单按会话所有，没有智能体就无处可写'
            待办列表=转待办列表(参数['todos'],是否允许并行)
            智能体=执行上下文.智能体
            if 智能体 is None:
                raise 待办错误('todo_write 需要一个拥有它的智能体会话')
            快照=[{'content':条目.内容,'status':条目.状态} for 条目 in 待办列表]
            智能体.session.追加('todo/write',{'todos':快照})
            计数={'pending':0,'inProgress':0,'completed':0}
            键按状态={'pending':'pending','in_progress':'inProgress','completed':'completed'}
            for 条目 in 快照:
                计数[键按状态[条目['status']]]+=1
            return {'todos':快照,'counts':计数}

        上下文.tools.登记(工具定义工具.定义工具({
            'name':'todo_write',
            'description':f'{描述头}{政策句}{描述尾}',
            'parameters':待办参数,
            'output':{'schema':待办输出模式,'render':渲染计数},
            'execute':执行,
            'presentCall':呈现调用,
        }))

default=工具_待办插件
