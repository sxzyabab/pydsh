'''面向模型的 skill 工具，以及会话里的技能目录。

目录本身是 目录.py 的 技能目录；本文件只做两件事：登记 skill 工具，
以及在每步决定要不要重新发布目录。
'''
from __future__ import annotations
lazy import re
lazy from collections.abc import Callable as 可调用
lazy from typing import TYPE_CHECKING as 仅类型检查,Annotated
lazy from pydantic import BaseModel,ConfigDict,Field
lazy from ...内核.工具 import 线上键
lazy from ...模型后端.llm import 消息工具
lazy from ..技能 import (
    目录基址,网址基址,不透明基址,技能文本工具,
    查找选项,技能目录快照,
)
lazy from . import 异常,目录
lazy from .目录 import 技能目录,目录工具,已调用技能名,目录历史,本步目录
lazy from .异常 import 工具技能错误,收成技能失败
lazy from ..技能 import 技能错误,技能未找到,技能不可调用
if 仅类型检查:
    from ...依赖.cordis import 上下文
    from ...内核.工具 import 工具执行

__all__=[#仅中文公开名；Cordis 英文槽不入表
    '工具_技能插件','目录描述默认最大长度','技能工具配置','工具技能错误',
    '技能目录','目录',
]

目录描述默认最大长度=500


class 技能工具配置(BaseModel):
    '技能工具的配置。缺席的键取默认值，未知键拒绝'
    model_config=ConfigDict(extra='forbid',populate_by_name=True,frozen=True)
    目录描述最大长度:int=Field(
        目录描述默认最大长度,alias='catalogDescriptionMaxLength',ge=3,
        description='技能目录里一条描述的最大长度，至少留三个字符给省略号')


class 技能查找工具:
    '按当前智能体收出技能查找选项'

    @staticmethod
    def 本次查找(上下文:上下文,智能体:object)->查找选项:
        '当前工作目录和观察作用域'
        工作目录=None if 智能体 is None else 上下文.workingDirectory.确保目录(智能体)
        return 查找选项(工作目录,智能体)


class 工具_技能插件:
    '登记 skill 工具，并只为同一次注册发布目录'
    依赖=['agents','tools','skills','workingDirectory']
    Config=技能工具配置

    def __init__(自身,上下文:上下文,配置值:技能工具配置):
        '记下上下文与已校验配置'
        自身.上下文=上下文
        自身.配置值=配置值

    def 初始化(自身):
        '装上 skill 工具，并在每步按同一次注册决定是否发目录'
        上下文=自身.上下文
        描述最大长度=自身.配置值.目录描述最大长度

        def 渲染结果(_参数:object,结果值:dict)->list:
            '把结构化技能结果渲染成规范 skill_content 文本块'
            资源基址=None
            协议=结果值.get('resourceBase')
            if 协议 is not None:
                if 协议['kind']=='directory':
                    资源基址=目录基址(路径=协议['path'])
                elif 协议['kind']=='url':
                    资源基址=网址基址(网址=协议['url'])
                else:
                    资源基址=不透明基址(描述=协议['description'])
            return [{'type':'text','text':技能文本工具.渲染正文(结果值['name'],结果值['content'],结果值['provider'],资源基址)}]

        def 呈现调用(技能名:str)->dict:
            '调用时通用读卡片'
            return {'card':'generic','title':'Load skill '+技能名,'kind':'read','rawInput':技能名}

        #输出先是结构化结果，渲染回调再把它变成 skill_content
        @上下文.tools.登记(
            名称='skill',
            描述='加载一个可用技能的完整指令。在处理点名该技能或明显符合该技能的任务之前，用会话技能目录里的准确技能名调用它。',
            渲染=渲染结果,
            呈现调用=呈现调用,
        )
        def 加载技能(
            技能名:Annotated[str,线上键('name'),'可用技能列表中的准确技能名。'],
            *,
            执行,
        )->dict:
            '按精确技能名加载模型可调用技能正文'
            try:
                if 技能文本工具.是否技能名(技能名) is False:
                    raise 工具技能错误(f'非法技能名 "{技能名}"')
                查找=技能查找工具.本次查找(上下文,执行.智能体)
                #先看摘要判断策略，再读正文——策略不通过就不必读盘
                摘要表={一份.名字:一份 for 一份 in 上下文.skills.列出(查找)}
                摘要=摘要表.get(技能名)
                if 摘要 is None:
                    raise 技能未找到(f'技能 "{技能名}" 未知或已不可用')
                if 摘要.可给模型 is False:
                    raise 技能不可调用(f'技能 "{技能名}" 不可供模型调用')
                一条=上下文.skills.获取记录(技能名,查找)
                if 一条 is None:
                    raise 技能未找到(f'技能 "{技能名}" 未知或已不可用')
                return 一条.技能.工具结果(一条.提供方名)
            except (工具技能错误,技能错误) as 错误:
                收成技能失败(错误)

        技能工具=加载技能#装饰器已登记，这里只留句柄给目录监听比对身份

        def 用户调用监听(派发对象:object,载荷:dict,下一步:可调用)->dict:
            '用户显式技能调用：声称用户消息里以空白为界的 /name 若是用户可调用技能，则把渲染后的正文作为指令上下文追加在本步其余注入之后'
            #瀑布先让后面的目录监听跑完，正文排在目录之后
            决策=下一步()
            if 决策['kind']=='reject':
                return 决策
            名称列表=已调用技能名(载荷.get('messages'))
            if len(名称列表)==0:
                return 决策
            查找=技能查找工具.本次查找(上下文,载荷['agent'])
            注入列表=[]
            for 手势名 in 名称列表:
                一条=上下文.skills.获取记录(手势名,查找)
                if 一条 is None or 一条.技能.可给用户 is False:#认不出或用户不可调用，仍当普通散文
                    continue
                注入列表.append(消息工具.创建用户消息({
                    'content':[{'type':'text','text':一条.技能.渲染(一条.提供方名)}],
                    'source':{'kind':'skill-invocation','name':手势名,'form':'instructions'},
                }))
            if len(注入列表)==0:
                return 决策
            return {'kind':'enter','messages':目录工具.决策消息(决策)+注入列表}

        上下文.监听('agent/pre-step',用户调用监听)

        def 目录监听(派发对象:object,载荷:dict,下一步:可调用)->dict:
            '在工具之后注册，使反向拆除先去掉指引。恰好这次定义身份防止仅同名 skill 的作用域遮蔽继承本目录'
            #先走完后面的监听器；拒绝则目录不动
            决策=下一步()
            if 决策['kind']=='reject':
                return 决策
            智能体=载荷['agent']
            工具可见=上下文.tools.获取(技能工具.名称,智能体) is 技能工具#认的是这一次注册，不是同名工具
            if 工具可见 is True:
                快照=上下文.skills.快照(技能查找工具.本次查找(上下文,智能体))
            else:
                快照=技能目录快照((),True)#不可见时用空目录撤回旧目录
            if 快照.可缓存 is False:
                return 决策#这次结果可能已过期，保留上次
            可见技能=[一份 for 一份 in 快照.技能表 if 一份.可给模型]
            新目录=技能目录.从技能(可见技能,描述最大长度)
            本步=本步目录(目录工具.决策消息(决策))
            已发布=目录历史(智能体)

            #表面已是这份目录时，只撤掉本步重复的那一条
            if 已发布 is not None and 已发布.摘要==新目录.摘要:
                return 自身._去掉本步目录(决策,本步)
            if 本步 is not None and 本步[0].摘要==新目录.摘要:
                return 决策

            #从未发布且现在仍空，不发首次空目录
            if 已发布 is None and 新目录.空:
                return 自身._去掉本步目录(决策,本步)

            #发布过就整表替换，否则首次；本步已有目录则按 id 换掉
            消息=新目录.替换消息() if 已发布 is not None else 新目录.首次消息()
            return 自身._换入目录(决策,本步,消息)

        上下文.监听('agent/pre-step',目录监听)

    @staticmethod
    def _去掉本步目录(决策:dict,本步:tuple|None)->dict:
        '本步已经带了目录但它不该存在时，把那条消息摘掉'
        if 本步 is None:
            return 决策
        目录消息标识=本步[1]['id']
        return {'kind':'enter','messages':[
            消息 for 消息 in 目录工具.决策消息(决策) if 消息['id']!=目录消息标识
        ]}

    @staticmethod
    def _换入目录(决策:dict,本步:tuple|None,新消息:dict)->dict:
        '本步已有目录就原位换掉，否则追加到末尾'
        全部消息=目录工具.决策消息(决策)
        if 本步 is None:
            return {'kind':'enter','messages':全部消息+[新消息]}
        目录消息标识=本步[1]['id']
        return {'kind':'enter','messages':[
            新消息 if 现有['id']==目录消息标识 else 现有
            for 现有 in 全部消息
        ]}


default=工具_技能插件
