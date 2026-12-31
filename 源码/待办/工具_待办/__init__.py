from __future__ import annotations
lazy import json
lazy from typing import TYPE_CHECKING as 仅类型检查,Annotated,Literal
lazy from ...会话.会话投影 import 投影定义
lazy from ...工具.值 import 解析数据类,字段
lazy from . import 异常,类型,配置
lazy from .异常 import 待办错误
lazy from .类型 import 待办条目,待办状态
lazy from .配置 import 待办配置
if 仅类型检查:
    from ...依赖.cordis import 上下文
    from ...内核.工具 import 工具执行
    from ...内核.会话 import 会话事件
__all__=['待办配置','待办条目','待办状态','待办错误','异常','类型','配置','工具_待办插件']

待办态=Literal['pending','in_progress','completed']#字段注解用的三态；运行时判定用 待办状态 那个值列表


@解析数据类(错误=待办错误)
class 待办写入条目:
    '模型写下的一条待办'
    内容:str=字段(键名='content',最小长度=1)
    状态:待办态=字段(键名='status')


@解析数据类(错误=待办错误)
class 待办计数:
    '三态计数'
    未开始:int=字段(键名='pending')
    进行中:int=字段(键名='inProgress')
    已完成:int=字段(键名='completed')


@解析数据类(错误=待办错误)
class 待办写入结果:
    'todo_write 的输出：落盘的整表与三态计数'
    清单:tuple=字段(键名='todos')
    计数:待办计数=字段(键名='counts')


#下面四段是模型可见描述，原文照写。只有政策句随配置变化
描述头=(
    '记录并更新任务清单，用来规划多步工作并展示进度；琐碎的'
    '单步任务则跳过。动手前为每个具体步骤添加一条待办。'
)
描述并行='只要工作尚未完成，就把正在做的待办保持为 `in_progress`，仅当工作并行进行时才同时标多条。'
描述单活='只要工作尚未完成，就恰好保持一条待办为 `in_progress`。'
描述尾='一旦完成，立即把该待办标为 `completed`。'


def 呈现调用(todos:tuple)->dict:
    '通用卡片。原始输入是这次提交的整表'
    return {'card':'generic','title':'更新待办清单','kind':'other','rawInput':[条目.转字典() for 条目 in todos]}



class 工具_待办插件:
    '登记 todos 投影，并在 tools 上登记 todo_write'
    依赖=['tools','sessionProjections']
    Config=待办配置

    def __init__(自身,上下文:上下文,配置值:待办配置):
        '记下上下文与已校验配置'
        自身.上下文=上下文
        自身.配置值=配置值

    def 初始化(自身):
        上下文=自身.上下文
        是否允许并行=自身.配置值.是否允许并行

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

        上下文.sessionProjections.登记(投影定义('todos',2,None,待办初始,待办折叠,待办视图))
        政策句=描述并行 if 是否允许并行 else 描述单活

        @上下文.tools.登记(名称='todo_write',描述=f'{描述头}{政策句}{描述尾}')
        def 写入待办(todos:Annotated[tuple[待办写入条目,...],'完整任务清单，替换此前的任何清单。'],
                    执行:工具执行)->待办写入结果:
            '校验后把整表写入调用方智能体的会话。清单按会话所有，没有智能体就无处可写'
            待办列表=[]
            见过的内容=set()
            进行中条数=0
            for 原始条目 in todos:
                内容=原始条目.内容.strip()
                if 内容=='':
                    raise 待办错误('待办条目非法：`content` 必须是非空字符串')
                if 内容 in 见过的内容:
                    内容引文=json.dumps(内容,ensure_ascii=False,separators=(',',':'),allow_nan=False)
                    raise 待办错误(f'待办条目非法：content 重复 {内容引文}')
                见过的内容.add(内容)
                if 原始条目.状态=='in_progress':
                    进行中条数+=1
                待办列表.append(待办条目(内容,原始条目.状态))
            if (not 是否允许并行) and 进行中条数>1:
                raise 待办错误(f'待办条目非法：至多一条 in_progress（实际 {进行中条数} 条）')
            智能体=执行.智能体
            if 智能体 is None:
                raise 待办错误('todo_write 需要一个拥有它的智能体会话')
            快照=[{'content':条目.内容,'status':条目.状态} for 条目 in 待办列表]
            智能体.session.追加('todo/write',{'todos':快照})
            未开始=0
            进行中=0
            已完成=0
            for 条目 in 快照:
                if 条目['status']=='pending':
                    未开始+=1
                elif 条目['status']=='in_progress':
                    进行中+=1
                else:
                    已完成+=1
            return 待办写入结果(tuple(快照),待办计数(未开始,进行中,已完成))


default=工具_待办插件
