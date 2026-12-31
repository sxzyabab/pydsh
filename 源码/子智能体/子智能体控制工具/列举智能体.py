from __future__ import annotations
lazy from typing import TYPE_CHECKING as 仅类型检查,Annotated,Literal
lazy from dataclasses import dataclass as 数据类
lazy from ...内核.工具 import 工具执行,线上键

lazy from ..子智能体 import 子智能体错误
lazy from ..子智能体工具 import 工具子智能体错误,子智能体工具失败工具
if 仅类型检查:
    from ...依赖.cordis import 上下文
    from ...内核.智能体 import 智能体注册表

__all__=[
    '列举智能体插件',
    '列举智能体作用域','列举智能体规格',
    '列举智能体工具','状态于',
]

列举智能体作用域=('children','descendants')


@数据类(frozen=True)
class 列举智能体规格:
    '内部必填作用域'
    作用域:str


@数据类(frozen=True)
class 子体条目:
    '面向模型的一条子体'
    种类:Literal['child']='child'
    标识:str=''
    标签:str=''
    状态:Literal['running','inactive']='inactive'
    父:str|None=None
    深度:float|None=None

    def 转字典(自身)->dict:
        '写成线协议值；缺席的父与深度不写'
        结果={'kind':自身.种类,'id':自身.标识,'label':自身.标签,'status':自身.状态}
        if 自身.父 is not None:
            结果['parent']=自身.父
        if 自身.深度 is not None:
            结果['depth']=自身.深度
        return 结果


@数据类(frozen=True)
class 诊断条目:
    '面向模型的一条诊断'
    种类:Literal['diagnostic']='diagnostic'
    标识:str=''
    原因:Literal['corrupt','unsupported','unavailable']='unavailable'
    父:str|None=None
    深度:float|None=None

    def 转字典(自身)->dict:
        '写成线协议值；缺席的父与深度不写'
        结果={'kind':自身.种类,'id':自身.标识,'reason':自身.原因}
        if 自身.父 is not None:
            结果['parent']=自身.父
        if 自身.深度 is not None:
            结果['depth']=自身.深度
        return 结果


class 列举智能体工具:
    '列举智能体工具的请求解析与条目投影'

    @staticmethod
    def 解析列举智能体请求(作用域:str|None)->列举智能体规格:
        '把可选作用域解析成内部必填规格；缺省为 children'
        if 作用域 is None:
            return 列举智能体规格('children')
        return 列举智能体规格(作用域)

    @staticmethod
    def 投影(智能体服务:智能体注册表,条目:object,位置:object=None)->object|None:
        '把一行服务条目投影成面向模型的条目，或省略一次性子体'
        父=None if 位置 is None else 位置.父标识
        深度=None if 位置 is None else 位置.深度
        if 条目.种类=='diagnostic':
            return 诊断条目(标识=条目.标识,原因=条目.原因,父=父,深度=深度)
        if 条目.模式!='continuable':
            return None
        return 子体条目(标识=条目.标识,标签=条目.标签,状态=状态于(智能体服务,条目.标识),父=父,深度=深度)


def 状态于(智能体服务:智能体注册表,标识:object)->str:
    '经活 Agent 注册表报告回合活动：正在跑为 `running`，否则 `inactive`'
    智能体=智能体服务.获取(标识)
    if 智能体 is not None and 智能体.状态=='running':
        return 'running'
    return 'inactive'


class 列举智能体插件:
    '登记 `list_agents` 工具'
    依赖=['tools','subagents','agents']

    def __init__(自身,上下文:上下文,配置值:dict|None=None):
        '记下上下文与原始配置'
        自身.上下文=上下文
        自身.配置值=配置值

    def 初始化(自身):
        上下文=自身.上下文

        def 渲染(作用域:str|None,条目列表:tuple)->list:
            '按作用域渲染列表文本块；空列表渲染 `(no subagents)`'
            请求=列举智能体工具.解析列举智能体请求(作用域)
            if len(条目列表)==0:
                正文='（没有子智能体）'
            else:
                行列表=[]
                for 条目 in 条目列表:
                    字典=条目.转字典()
                    if 请求.作用域=='descendants':
                        处=' 父='+str(字典.get('parent'))+' 深度='+str(字典.get('depth'))
                    else:
                        处=''
                    if 字典['kind']=='child':
                        行列表.append(str(字典['id'])+' ['+str(字典['status'])+']'+处+' — '+str(字典['label']))
                    else:
                        行列表.append(str(字典['id'])+' [诊断: '+str(字典['reason'])+']'+处)
                正文='\n'.join(行列表)
            return [{'type':'text','text':正文}]

        @上下文.tools.登记(名称='subagent_list',渲染=渲染)
        def 列举(
            作用域:Annotated[str|None,线上键('scope'),'children（默认）只列直接子体；descendants 走完你下方的整棵树。']=None,
            *,
            执行:工具执行,
        )->tuple:
            '''按持久 id 和标签列出你可续跑的后台子智能体。

            用它回忆你启动了哪些，不要用来轮询完成——某个结束时会通知你。
            状态来自活动注册表：running 表示该智能体此刻正在工作；inactive 表示
            没有回合在执行，无论子体已加载还是必须恢复。inactive 不表示任务完成、
            成功、失败，也不表示在等待其他智能体。`send_message` 会在最近的步边界
            引导正在运行的子体，或为 inactive 子体开始或恢复一个回合，直接子体在
            任何状态下都仍是 `send_message` 的候选。这份快照不是投递承诺——
            `send_message` 做权威检查，仍可能失败。读不到的子体只在 `descendants`
            作用域里作为诊断报告。作用域 `descendants` 按稳定的前序走完你下方的
            整棵树，并为每条标上其持久直接父会话 id 与深度。你只能对深度为 1 的
            条目使用 `send_message`；更深的条目只是 `interrupt_agent` 的候选。
            '''
            if 执行.智能体 is None:
                raise 工具子智能体错误('list_agents 需要调用方智能体（exec.agent 未定义）','NO_AGENT')
            父智能体=执行.智能体
            请求=列举智能体工具.解析列举智能体请求(作用域)
            try:
                if 请求.作用域=='children':
                    条目列表=上下文.subagents.列出子体(父智能体.id,None)
                elif 请求.作用域=='descendants':
                    条目列表=上下文.subagents.列出后代(父智能体.id,None)
                else:
                    raise ValueError('列举智能体的作用域不认识：'+repr(请求.作用域))
            except 子智能体错误 as 错误:
                子智能体工具失败工具.作为工具失败(错误)
            结果=[]
            for 条目 in 条目列表:
                if 请求.作用域=='descendants':
                    投影行=列举智能体工具.投影(上下文.agents,条目,条目)
                else:
                    投影行=列举智能体工具.投影(上下文.agents,条目)
                if 投影行 is not None:
                    结果.append(投影行)
            return tuple(结果)

        return 列举


default=列举智能体插件
