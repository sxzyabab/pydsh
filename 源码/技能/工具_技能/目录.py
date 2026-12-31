'''技能目录：本会话可见技能的那份清单，以及它怎么进会话、怎么跟历史比对。

目录是一条持久化的 user 消息，带 source.kind = skill-catalog。它只含名字与描述，
不含正文与绝对路径。目录要不要重新发布，靠条目列表本身的摘要判断，而不是靠渲染出的散文——
周围的 system-reminder 框架是写给模型看的，不该决定发布时机。

这个文件里只有「一份目录」这一个概念。它是值，自己会渲染、自己会算摘要。
'''
from __future__ import annotations
lazy import re
lazy from dataclasses import dataclass as 数据类
lazy from typing import TYPE_CHECKING as 仅类型检查
lazy from ...基础设施.通用工具 import 紧凑json编码,摘要十六进制
lazy from ...模型后端.llm import 消息工具
lazy from ..技能 import 技能,技能文本工具
if 仅类型检查:
    from ...内核.会话 import 会话事件

目录来源种类='skill-catalog'#会话事件里标记这条目录的 source.kind
技能手势=re.compile(r'(^|\s)/([a-z0-9]+(?:-[a-z0-9]+)*)(?=\s|\Z)',re.ASCII)#用户消息里以空白为界的 /name
省略号='...'#占三个字符


@数据类(frozen=True)
class 目录条目:
    '写进会话的一条目录。名字和描述是这条消息自己的字段'
    名字:str
    描述:str

    def 转字典(自身)->dict:
        '会话落盘用的线路字典'
        return {'name':自身.名字,'description':自身.描述}

    @classmethod
    def 从原始(类,数据:object)->目录条目|None:
        '从会话来源字典读出一条。读不出来交回 None，由调用方决定整条目录算不算可读'
        if type(数据) is not dict:
            return None
        名=数据.get('name')
        描述=数据.get('description')
        if not isinstance(名,str) or 名=='' or not isinstance(描述,str):
            return None
        return 类(名,描述)


@数据类(frozen=True)
class 技能目录:
    '''本会话可见技能的一份清单。

    构造时就把描述规范化并截断，因此同一个技能在目录里永远长同一个样子，
    摘要因此只随条目变化。
    '''
    条目列表:tuple
    描述最大长度:int=500

    @classmethod
    def 从技能(类,技能列表:list,描述最大长度:int)->技能目录:
        '按名字排序，把每份技能的描述规范化并截断'
        条目列表=tuple(
            目录条目(一份.名字,类._规范描述(一份.描述,描述最大长度))
            for 一份 in sorted(技能列表,key=lambda 项:项.名字)
        )
        return 类(条目列表,描述最大长度)

    @staticmethod
    def _规范描述(描述:str,最大长度:int)->str:
        '压掉连续空白，超长按字符数截断。未转义——转义只在渲染时施加'
        规范化=re.sub(r'\s+',' ',描述,count=0,flags=re.ASCII).strip()
        if len(规范化)<=最大长度:
            return 规范化
        return 规范化[0:最大长度-len(省略号)]+省略号

    def __len__(自身)->int:
        '目录里有几条'
        return len(自身.条目列表)

    def __iter__(自身):
        '逐条遍历'
        return iter(自身.条目列表)

    @property
    def 摘要(自身)->str:
        '目录身份。逐条编码再拼，避免靠分隔符划边界'
        片段=[紧凑json编码([条目.名字,条目.描述]) for 条目 in 自身.条目列表]
        return 摘要十六进制('\n'.join(片段))

    @property
    def 空(自身)->bool:
        '一条也没有'
        return len(自身.条目列表)==0

    @property
    def 渲染行(自身)->list:
        '面向模型的目录行。名称已过技能名文法，不含可转义字符，因此只转义描述'
        return [f'- `{条目.名字}`: {技能文本工具.转义文本(条目.描述)}' for 条目 in 自身.条目列表]

    def 首次消息(自身)->dict:
        '构造首次发布的目录 user 消息'
        行列表=[
            '<system-reminder>',
            '技能是一组可复用的、针对具体任务的说明。本会话可用的技能如下：',
            '',
            '<available_skills>',
        ]
        行列表.extend(自身.渲染行)
        行列表.extend([
            '</available_skills>',
            '',
            '如果用户点名某项技能，或任务明显符合某项技能的描述，在采取任务动作之前，用准确的技能名调用 `skill` 工具。加载所有适用的技能，然后遵循其完整说明。这份目录只有摘要；在技能被加载之前，不要推断或遵循它的说明。',
            '用户也可以直接调用某项技能；届时其 <skill_content> 块会出现在这次对话里。遵循它，并且不要为该技能再次调用 `skill` 工具。',
            '</system-reminder>',
        ])
        return 自身._消息(行列表,{'kind':目录来源种类,'form':'catalog'})

    def 替换消息(自身)->dict:
        '构造带 update 标记的替换目录 user 消息。空目录与非空目录文案不同'
        if 自身.空:
            可用性=[
                '目前没有技能可通过 `skill` 工具使用。不要使用更早技能目录里的名称。',
                '用户仍可以直接调用某项技能；届时其 <skill_content> 块会出现在这次对话里。遵循它，并且不要为它调用 `skill` 工具。',
            ]
        else:
            可用性=[
                '只使用这份替换目录里的名称。如果用户点名了列出的技能，或任务明显符合其描述，在行动之前用准确的名称调用 `skill` 工具。',
                '用户也可以直接调用某项技能；届时其 <skill_content> 块会出现在这次对话里。遵循它，并且不要为该技能再次调用 `skill` 工具。',
            ]
        行列表=[
            '<system-reminder>',
            '可用技能目录已更换。这份完整目录替换本会话中此前每一份可用技能列表：',
            '',
            '<available_skills>',
        ]
        行列表.extend(自身.渲染行)
        行列表.extend(['</available_skills>','']+可用性+['</system-reminder>'])
        return 自身._消息(行列表,{'kind':目录来源种类,'form':'catalog','update':True})

    def _消息(自身,行列表:list,来源:dict)->dict:
        '目录消息的公共形状：正文拼成一段，条目同时落进来源'
        来源['entries']=[条目.转字典() for 条目 in 自身.条目列表]
        return 消息工具.创建用户消息({
            'content':[{'type':'text','text':'\n'.join(行列表)}],
            'source':来源,
        })


################################ 会话历史里的目录 ################################

class 目录工具:
    '从会话消息读目录、来源种类与步进决策消息'

    @staticmethod
    def 读目录(来源:object)->技能目录|None:
        '''一条持久目录消息的条目。

        会话事件可能是恢复、分叉或外部写入的种子，种子校验只保证来源对象带非空 kind，
        因此这里读不出来就交回 None，而不是在步进监听器里抛错。
        '''
        if not isinstance(来源,dict):
            return None
        条目列表=来源.get('entries')
        if not isinstance(条目列表,(list,tuple)):
            return None
        可读=[]
        for 条目 in 条目列表:
            一条=目录条目.从原始(条目)
            if 一条 is None:
                return None
            可读.append(一条)
        return 技能目录(tuple(可读))

    @staticmethod
    def 消息来源种类(消息:dict)->str|None:
        '读消息 source.kind。消息是跨包 dict'
        来源=消息.get('source')
        return 来源.get('kind') if isinstance(来源,dict) else None

    @staticmethod
    def 决策消息(决策:dict)->list:
        '取出步进决策上的消息列表。缺键或 None 当空列表'
        消息列表=决策.get('messages')
        return list(消息列表) if 消息列表 is not None else []


def 事件来源种类(事件:会话事件)->str|None:
    '读会话事件 数据.source.kind。事件是会话事件对象，载荷仍是 dict'
    return 目录工具.消息来源种类(事件.数据 if isinstance(事件.数据,dict) else {})


def 目录历史(智能体:object)->技能目录|None:
    '从近到远扫描会话事件，交回最近一条仍在表面上的目录；没有则 None'
    会话=智能体.session
    节点=会话.surface.nodes
    可见=set(节点 if 节点 is not None else ())
    事件列表=会话.events or []
    下标=len(事件列表)-1#从近到远，先碰到的可见目录才算当前表面
    while 下标>=0:
        事件=事件列表[下标]
        下标-=1
        if 事件.类型!='user/message':
            continue
        if 事件来源种类(事件)!=目录来源种类:
            continue
        一份=目录工具.读目录(事件.数据.get('source'))
        if 一份 is None:
            continue
        if 事件.序号 in 可见:
            return 一份
    return None


def 本步目录(消息列表:list|None)->tuple|None:
    '扫描本步消息，交回第一份可读目录与它所在的那条消息'
    for 消息 in 消息列表 or ():
        if 目录工具.消息来源种类(消息)!=目录来源种类:
            continue
        一份=目录工具.读目录(消息.get('source'))
        if 一份 is not None:
            return 一份,消息
    return None


def 已调用技能名(消息列表:list|None)->list:
    '''从声称用户消息中取出 /name 手势词元，按首次出现去重。

    只扫描直接用户输入的每一个文本块；其它来源不能伪造手势。
    '''
    名称列表=[]
    for 消息 in 消息列表 or ():
        if 目录工具.消息来源种类(消息)!='user':#其它来源不能伪造手势
            continue
        for 文本块 in 消息.get('content') or ():
            if 文本块.get('type')!='text':
                continue
            文本=文本块.get('text')
            if not isinstance(文本,str):
                continue
            for 匹配 in 技能手势.finditer(文本):
                名=匹配.group(2)
                if 名 is not None and 名 not in 名称列表:
                    名称列表.append(名)
    return 名称列表


__all__=[
    '目录来源种类','技能手势','省略号',
    '目录条目','技能目录','目录工具',
    '事件来源种类','目录历史','本步目录','已调用技能名',
]
