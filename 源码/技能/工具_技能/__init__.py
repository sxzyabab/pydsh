from __future__ import annotations
from ...基础设施.通用工具 import 紧凑json编码,摘要十六进制
import re
from collections.abc import Callable as 可调用
from dataclasses import dataclass as 数据类
from typing import TYPE_CHECKING as 仅类型检查
from ...依赖.schemastery import 数字字段
from ...内核.工具 import 工具定义工具
from ...模型后端.llm import 消息工具
from ..技能 import (
    技能,
    目录基址,
    网址基址,
    不透明基址,
    转义文本,
    是否技能名,
    查找选项,
    技能目录快照,
)
from . import 异常
from .异常 import 工具技能错误,收成技能失败
from ..技能 import 技能错误,技能未找到,技能不可调用
if 仅类型检查:
    from ...依赖.cordis import 上下文
    from ...内核.会话 import 会话事件
    from ...内核.工具 import 工具执行

__all__=[#仅中文公开名；Cordis 英文槽不入表
    '工具_技能插件','目录描述默认最大长度','技能手势','配置','工具技能错误',
]#公开面结束

目录描述默认最大长度=500
技能手势=re.compile(r'(^|\s)/([a-z0-9]+(?:-[a-z0-9]+)*)(?=\s|\Z)',re.ASCII)#用户消息里以空白为界的 /name
配置={
    'catalogDescriptionMaxLength':数字字段(默认值=目录描述默认最大长度),
}

def 本次查找(上下文:上下文,智能体:object)->查找选项:
    '当前工作目录和观察作用域'
    if 智能体 is None:
        工作目录=None
    else:
        工作目录=上下文.workingDirectory.确保目录(智能体)
    return 查找选项(工作目录,智能体)

@数据类(frozen=True)
class 目录条目:
    '写进会话的一条目录。名字和描述是这条消息自己的字段'
    技能名:str
    描述:str

    def 转字典(自身)->dict:
        '会话落盘用的线路字典'
        return {'name':自身.技能名,'description':自身.描述}

    @classmethod
    def 从原始(类,数据:object)->目录条目|None:
        '从会话来源字典读出一条'
        if type(数据) is not dict:
            return None
        if 'name' not in 数据 or 'description' not in 数据:
            return None
        名=数据['name']
        描述=数据['description']
        if isinstance(名,str) is False or 名=='' or isinstance(描述,str) is False:
            return None
        return 类(名,描述)

def 目录源条目(技能列表:list,描述最大长度:int)->list:
    '写进会话的目录条目。名字和描述是这条消息自己的字段'
    结果=[]
    for 一份 in 技能列表:
        结果.append(目录条目(一份.技能名,目录描述(一份.描述,描述最大长度)))
    return 结果

def 校验正整数(名:str,整数:object,下限:int=1):
    '配置入口正整数断言，排除布尔，非法则在加载时大声失败'
    if isinstance(整数,bool):#布尔是 int 的子类，不能当成配置数字
        raise 工具技能错误('tool-skill: '+名+' 必须是大于等于 '+str(下限)+' 的整数')
    if isinstance(整数,float) and 整数.is_integer():#整值浮点收成整数
        整数=int(整数)
    if not isinstance(整数,int) or 整数<下限:
        raise 工具技能错误('tool-skill: '+名+' 必须是大于等于 '+str(下限)+' 的整数')

def 目录描述(描述:str,最大长度:int)->str:
    '规范化、长度受限的描述，恰好是目录发布它的样子（未转义）。按字符数截断'
    规范化=re.sub(r'\s+',' ',描述,count=0,flags=re.ASCII).strip()
    if len(规范化)<=最大长度:
        return 规范化
    return 规范化[0:最大长度-3]+'...'#省略号占三个字符

def 渲染目录条目(条目列表:list)->list:
    '面向模型的目录行，从源所记录的同一批条目投影。伪 XML 转义属于此框架，不属于已发布事实，因此在此施加且永不存储。名称已经技能名文法校验，不含可转义字符。条目是 dict'
    行列表=[]
    for 条目 in 条目列表:
        行列表.append('- `'+条目.技能名+'`: '+转义文本(条目.描述))
    return 行列表

def 摘要目录条目(条目列表:list)->str:
    '目录身份基于持久条目列表，而不是渲染出的散文。变的是条目；周围的 system-reminder 框架是写给模型的，不得决定是否需要重新发布。条目是 dict'
    片段列表=[]
    for 条目 in 条目列表:#逐条编码，避免靠分隔符拼边界
        片段列表.append(紧凑json编码([条目.技能名,条目.描述]))
    规范='\n'.join(片段列表)
    return 摘要十六进制(规范)

def 读取目录条目(来源:object)->list|None:
    '一条持久目录消息的条目，记录不可用则 None。会话事件可能是恢复、分叉或外部写入的种子，种子校验只保证来源对象带非空 kind；不可读记录被当作不是本插件的目录，而不是在步进监听器里抛错。来源是 dict'
    if 来源 is None or 'entries' not in 来源:
        return None
    条目列表=来源['entries']
    if not isinstance(条目列表,(list,tuple)):
        return None
    可读=[]
    for 条目 in 条目列表:
        一条=目录条目.从原始(条目)
        if 一条 is None:
            return None
        可读.append(一条)
    return 可读

def 事件来源种类(事件:会话事件)->str|None:
    '读会话事件 数据.source.kind。事件是会话事件对象，载荷仍是 dict'
    数据=事件.数据
    if 数据 is None or 'source' not in 数据:
        return None
    来源=数据['source']
    if 来源 is None or 'kind' not in 来源:
        return None
    return 来源['kind']

def 消息来源种类(消息:dict)->str|None:
    '读消息 source.kind。消息是跨包 dict'
    if 'source' not in 消息:
        return None
    来源=消息['source']
    if 来源 is None or 'kind' not in 来源:
        return None
    return 来源['kind']

@数据类
class 目录记忆:
    '会话里最近一次技能目录'
    曾发布:bool
    可见摘要:object=None

@数据类
class 本步目录:
    '这一步里已经有的目录消息'
    消息:object
    条目:list

def 目录历史(智能体:object)->目录记忆:
    '从近到远扫描会话事件，返回最近可见目录摘要以及是否曾发布过可读目录'
    会话=智能体.session
    节点=会话.surface.nodes
    可见=set(节点 if 节点 is not None else [])
    事件列表=会话.events
    if 事件列表 is None:
        事件列表=[]
    曾发布=False
    下标=len(事件列表)-1#从近到远，先碰到的可见目录才算当前表面
    while 下标>=0:
        事件=事件列表[下标]
        下标-=1
        if 事件.类型!='user/message':
            continue
        if 事件来源种类(事件)!='skill-catalog':
            continue
        数据=事件.数据
        条目列表=读取目录条目(数据['source'])
        if 条目列表 is None:
            continue
        摘要=摘要目录条目(条目列表)
        曾发布=True
        if 事件.序号 in 可见:
            return 目录记忆(曾发布,摘要)
    return 目录记忆(曾发布)

def 目录消息(消息列表:list|None)->本步目录|None:
    '扫描本步消息，返回第一份可读技能目录及其条目。消息是 dict'
    if 消息列表 is None:
        return None
    for 消息 in 消息列表:
        if 消息来源种类(消息)!='skill-catalog':
            continue
        条目列表=读取目录条目(消息['source'])
        if 条目列表 is not None:
            return 本步目录(消息,条目列表)
    return None

def 已调用技能名(消息列表:list|None)->list:
    '从声称用户消息中取出 /name 手势词元，按首次出现去重。扫描直接用户输入的每一个文本块；其它来源不能伪造手势。消息是 dict'
    名称列表=[]
    if 消息列表 is None:
        return 名称列表
    for 消息 in 消息列表:
        if 消息来源种类(消息)!='user':#其它来源不能伪造手势
            continue
        if 'content' not in 消息:
            continue
        内容=消息['content']
        if 内容 is None:
            continue
        for 文本块 in 内容:
            if 'type' not in 文本块 or 文本块['type']!='text':
                continue
            if 'text' not in 文本块:
                continue
            文本=文本块['text']
            if isinstance(文本,str) is False:
                continue
            for 匹配 in re.finditer(技能手势,文本):
                名=匹配.group(2)
                if 名 is not None and 名 not in 名称列表:
                    名称列表.append(名)
    return 名称列表

def 渲染目录消息(条目列表:list)->dict:
    '构造首次发布的 catalog 形态用户消息'
    #标签是目录结构；描述转义留在渲染目录条目
    行列表=[
        '<system-reminder>',
        '技能是一组可复用的、针对具体任务的说明。本会话可用的技能如下：',
        '',
        '<available_skills>',
    ]
    行列表.extend(渲染目录条目(条目列表))
    行列表.extend([
        '</available_skills>',
        '',
        '如果用户点名某项技能，或任务明显符合某项技能的描述，在采取任务动作之前，用准确的技能名调用 `skill` 工具。加载所有适用的技能，然后遵循其完整说明。这份目录只有摘要；在技能被加载之前，不要推断或遵循它的说明。',
        '用户也可以直接调用某项技能；届时其 <skill_content> 块会出现在这次对话里。遵循它，并且不要为该技能再次调用 `skill` 工具。',
        '</system-reminder>',
    ])
    return 消息工具.创建用户消息({
        'content':[{
            'type':'text',
            'text':'\n'.join(行列表),
        }],
        'source':{
            'kind':'skill-catalog',
            'form':'catalog',
            'entries':[一条.转字典() for 一条 in 条目列表],
        },
    })

def 渲染目录更新(条目列表:list)->dict:
    '构造带 update 标记的替换目录用户消息'
    #空目录与非空目录文案不同
    if len(条目列表)==0:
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
    行列表.extend(渲染目录条目(条目列表))
    行列表.extend(['</available_skills>','']+可用性+['</system-reminder>'])
    return 消息工具.创建用户消息({
        'content':[{
            'type':'text',
            'text':'\n'.join(行列表),
        }],
        'source':{
            'kind':'skill-catalog',
            'form':'catalog',
            'update':True,
            'entries':[一条.转字典() for 一条 in 条目列表],
        },
    })

def 获取决策消息(决策:dict)->list:
    '取出步进决策上的消息列表。决策是跨包 dict。缺键或 None 当空列表'
    if 'messages' not in 决策:
        return []
    消息列表=决策['messages']
    if 消息列表 is None:
        return []
    return list(消息列表)

class 工具_技能插件:
    '登记 skill 工具，并只为同一次注册发布目录'
    依赖=['agents','tools','skills','workingDirectory']
    Config=配置

    def __init__(自身,上下文:上下文,配置值:dict|None=None):
        '记下上下文与原始配置'
        自身.上下文=上下文
        自身.配置值=配置值

    def 初始化(自身):
        '装上 skill 工具，并在每步按同一次注册决定是否发目录'
        上下文=自身.上下文
        配置值=自身.配置值
        if 配置值 is None:
            配置值={}
        目录描述最大长度=配置值['catalogDescriptionMaxLength'] if 'catalogDescriptionMaxLength' in 配置值 else 目录描述默认最大长度
        校验正整数('catalogDescriptionMaxLength',目录描述最大长度,3)#下限 3，给省略号留三个字符
        def 渲染(参数:dict,结果值:dict)->list:
            '把结构化技能结果渲染成规范 skill_content 文本块'
            资源基址=None
            if 'resourceBase' in 结果值 and 结果值['resourceBase'] is not None:
                协议=结果值['resourceBase']
                if 协议['kind']=='directory':
                    资源基址=目录基址(协议['path'])
                elif 协议['kind']=='url':
                    资源基址=网址基址(协议['url'])
                else:
                    资源基址=不透明基址(协议['description'])
            一份=技能(
                技能名=结果值['name'],
                描述='',
                提供方名=结果值['provider'],
                正文=结果值['content'],
                资源基址=资源基址,
            )
            return [{'type':'text','text':一份.渲染()}]
        def 执行(参数:dict,执行上下文:工具执行)->dict:
            '按精确技能名加载模型可调用技能正文'
            try:
                技能名=参数['name'] if 'name' in 参数 else None
                if 是否技能名(技能名) is False:
                    raise 工具技能错误('非法技能名 "'+str(技能名)+'"')
                智能体=执行上下文.智能体
                查找=本次查找(上下文,智能体)
                摘要=None
                for 目录项 in 上下文.skills.列出(查找):
                    if 目录项.技能名==技能名:
                        摘要=目录项
                        break
                if 摘要 is None:
                    raise 技能未找到('技能 "'+技能名+'" 未知或已不可用')
                if 摘要.可给模型() is False:
                    raise 技能不可调用('技能 "'+技能名+'" 不可供模型调用')
                一份=上下文.skills.获取(技能名,查找)
                if 一份 is None:
                    raise 技能未找到('技能 "'+技能名+'" 未知或已不可用')
                if 一份.可给模型() is False:
                    raise 技能不可调用('技能 "'+技能名+'" 不可供模型调用')
                return 一份.工具结果()
            except (工具技能错误,技能错误) as 错误:
                收成技能失败(错误)
        def 呈现调用(参数:dict)->dict:
            '调用时通用读卡片。参数是工具入参 dict'
            return {
                'card':'generic',
                'title':'Load skill '+参数['name'],
                'kind':'read',
                'rawInput':参数['name'],
            }
        #输出先是结构化结果，渲染回调再把它变成 skill_content
        技能工具=工具定义工具.定义工具({
            'name':'skill',
            'description':'加载一个可用技能的完整指令。在处理点名该技能或明显符合该技能的任务之前，用会话技能目录里的准确技能名调用它。',
            'parameters':{
                'name':{'type':'string','required':True,'description':'可用技能列表中的准确技能名。'},
            },
            'output':{
                'schema':{
                    'type':'object',
                    'additionalProperties':False,
                    'properties':{
                        'name':{'type':'string','required':True},
                        'provider':{'type':'string','required':True},
                        'resourceBase':{
                            'oneOf':[
                                {
                                    'type':'object',
                                    'additionalProperties':False,
                                    'properties':{
                                        'kind':{'type':'string','required':True,'const':'directory'},
                                        'path':{'type':'string','required':True},
                                    },
                                },
                                {
                                    'type':'object',
                                    'additionalProperties':False,
                                    'properties':{
                                        'kind':{'type':'string','required':True,'const':'url'},
                                        'url':{'type':'string','required':True},
                                    },
                                },
                                {
                                    'type':'object',
                                    'additionalProperties':False,
                                    'properties':{
                                        'kind':{'type':'string','required':True,'const':'opaque'},
                                        'description':{'type':'string','required':True},
                                    },
                                },
                            ],
                        },
                        'content':{'type':'string','required':True},
                    },
                },
                'render':渲染,
            },
            'execute':执行,
            'presentCall':呈现调用,
        })
        上下文.tools.登记(技能工具)
        def 用户调用监听(派发对象:object,载荷:dict,下一步:可调用)->dict:
            '用户显式技能调用：声称用户消息里以空白为界的 /name 若是用户可调用技能，则把渲染后的正文作为指令上下文追加在本步其余注入之后。载荷是跨包 dict'
            #瀑布先让后面的目录监听跑完，正文排在目录之后
            决策=下一步()
            if 决策['kind']=='reject':
                return 决策
            名称列表=已调用技能名(载荷['messages'] if 'messages' in 载荷 else None)
            if len(名称列表)==0:
                return 决策
            智能体=载荷['agent']
            查找=本次查找(上下文,智能体)
            注入列表=[]
            for 手势名 in 名称列表:
                一份=上下文.skills.获取(手势名,查找)
                if 一份 is None or 一份.可给用户() is False:#认不出或用户不可调用，仍当普通散文
                    continue
                注入列表.append(消息工具.创建用户消息({
                    'content':[{'type':'text','text':一份.渲染()}],
                    'source':{'kind':'skill-invocation','name':手势名,'form':'instructions'},
                }))
            if len(注入列表)==0:
                return 决策
            return {'kind':'enter','messages':获取决策消息(决策)+注入列表}
        上下文.监听('agent/pre-step',用户调用监听)
        def 目录监听(派发对象:object,载荷:dict,下一步:可调用)->dict:
            '在工具之后注册，使反向拆除先去掉指引。恰好这次定义身份防止仅同名 skill 的作用域遮蔽继承本目录。载荷是跨包 dict'
            #先走完后面的监听器；拒绝则目录不动
            决策=下一步()
            if 决策['kind']=='reject':
                return 决策

            #不可见时用空快照撤回旧目录；发现不完整则保留上次
            智能体=载荷['agent']
            工具可见=上下文.tools.获取(技能工具.名称,智能体) is 技能工具#认的是这一次注册，不是同名工具
            if 工具可见 is True:
                快照=上下文.skills.快照(本次查找(上下文,智能体))
            else:
                快照=技能目录快照([],True)
            if 快照.完整 is False:
                return 决策
            技能列表=[]
            for 技能项 in 快照.技能列表:
                if 技能项.可给模型():
                    技能列表.append(技能项)
            条目列表=目录源条目(技能列表,目录描述最大长度)
            摘要=摘要目录条目(条目列表)
            历史=目录历史(智能体)
            目录消息对象=目录消息(获取决策消息(决策))

            #表面已是这份目录时，只撤掉本步重复的那一条
            if 历史.可见摘要 is not None and 历史.可见摘要==摘要:
                if 目录消息对象 is None:
                    return 决策
                过滤后=[]
                目录消息标识=目录消息对象.消息['id']
                for 消息 in 获取决策消息(决策):
                    if 消息['id']!=目录消息标识:
                        过滤后.append(消息)
                return {'kind':'enter','messages':过滤后}
            if 目录消息对象 is not None and 摘要目录条目(目录消息对象.条目)==摘要:
                return 决策

            #从未发布且现在仍空，不发首次空目录
            if 历史.曾发布 is False and len(技能列表)==0:
                if 目录消息对象 is None:
                    return 决策
                过滤后=[]
                目录消息标识=目录消息对象.消息['id']
                for 消息 in 获取决策消息(决策):
                    if 消息['id']!=目录消息标识:
                        过滤后.append(消息)
                return {'kind':'enter','messages':过滤后}

            #发布过就整表替换，否则首次；本步已有目录则按 id 换掉
            if 历史.曾发布 is True:
                目录=渲染目录更新(条目列表)
            else:
                目录=渲染目录消息(条目列表)
            if 目录消息对象 is None:
                return {'kind':'enter','messages':获取决策消息(决策)+[目录]}
            替换后=[]
            目录消息标识=目录消息对象.消息['id']
            for 消息 in 获取决策消息(决策):
                if 消息['id']==目录消息标识:
                    替换后.append(目录)
                else:
                    替换后.append(消息)
            return {'kind':'enter','messages':替换后}
        上下文.监听('agent/pre-step',目录监听)

default=工具_技能插件
