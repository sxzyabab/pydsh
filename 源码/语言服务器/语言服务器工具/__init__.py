'面向模型的 `lsp` 工具，叠在 `ctx.lsp` 之上'
from __future__ import annotations
lazy from collections.abc import Callable as 可调用
lazy from typing import TYPE_CHECKING as 仅类型检查,Annotated
lazy from pydantic import BaseModel,ConfigDict,Field
lazy from ...内核.工具 import 工具参数错误,线上键
lazy from ...工具.超时 import 定时器延迟上限毫秒
lazy import ntpath,posixpath,re
lazy from ..语言服务器 import (
    语言服务器错误,语言服务器需要工作区,失败码表,
    语言服务器查询请求,语言服务器定位结果,语言服务器悬停结果,语言服务器位置,
)
lazy from .呈现 import (
    默认最大位置数,默认最大结果字符数,语言服务器操作列表,工具查询输入,
    坐标校验工具,结果限制工具,文件路径工具,网址工具,
)
lazy from .异常 import 语言服务器工具失败
lazy from . import 呈现,异常
if 仅类型检查:
    from ...依赖.cordis import 上下文
    from ...内核.工具 import 工具执行

class 语言服务器失败工具:
    '把语言服务器失败收成工具失败'

    @staticmethod
    def 收成语言服务器失败(错误:object):
        '执行函数出口'
        if isinstance(错误,语言服务器错误):
            码=None
            for 类型,登记码 in 失败码表:
                if isinstance(错误,类型):
                    码=登记码
                    break
            if 码 is None:
                raise KeyError(f'没有登记边界码的语言服务器失败类型：{type(错误).__name__}')
            raise 语言服务器工具失败(str(错误),码) from 错误
        raise 错误

def 包成工具失败(函数:可调用)->可调用:
    '登记工具时套上'
    def 执行(参数:object,执行上下文:object)->object:
        '跑原来的执行函数，出口收成'
        try:
            return 函数(参数,执行上下文)
        except 语言服务器错误 as 错误:
            语言服务器失败工具.收成语言服务器失败(错误)
    return 执行

包名='@deepseek-ai/dsh-tool-lsp'
默认语言服务器工具超时毫秒=60000
语言服务器提示文本=('日常导航用 search/read。文本匹配含糊，或改动前需要精确的定义、实现或引用时，使用 lsp。'
    +'位置是光标处从 1 起算的行和字符（UTF-16）；不在符号上的位置可能没有结果。findReferences 始终包含声明。')

位置输出模式={#输出坐标是零基
    'type':'object',
    'additionalProperties':False,
    'properties':{
        'line':{'type':'integer','required':True},
        'character':{'type':'integer','required':True},
    },
}
范围输出模式={
    'type':'object',
    'additionalProperties':False,
    'properties':{
        'start':{**位置输出模式,'required':True},
        'end':{**位置输出模式,'required':True},
    },
}
语言服务器输出模式={
    'oneOf':[
        {
            'type':'object',
            'additionalProperties':False,
            'properties':{
                'kind':{'type':'string','required':True,'const':'locations'},
                'locations':{
                    'type':'array',
                    'required':True,
                    'items':{
                        'type':'object',
                        'additionalProperties':False,
                        'properties':{
                            'uri':{'type':'string','required':True},
                            'range':{**范围输出模式,'required':True},
                        },
                    },
                },
                'resolvedWorkspaceUri':{'type':'string','required':True},
            },
        },
        {
            'type':'object',
            'additionalProperties':False,
            'properties':{
                'kind':{'type':'string','required':True,'const':'hover'},
                'hover':{
                    'required':True,
                    'oneOf':[
                        {'type':'null'},
                        {
                            'type':'object',
                            'additionalProperties':False,
                            'properties':{
                                'contents':{'type':'string','required':True},
                                'range':范围输出模式,
                            },
                        },
                    ],
                },
            },
        },
    ],
}

__all__=[
    '包名','语言服务器工具插件','语言服务器工具配置','默认语言服务器工具超时毫秒','语言服务器提示文本',
    '语言服务器工具失败',
]


class 语言服务器工具配置(BaseModel):
    '校验后的结果上限与超时。缺席的键取默认值，未知键拒绝'
    model_config=ConfigDict(extra='forbid',populate_by_name=True,frozen=True)
    最大位置数:int=Field(默认最大位置数,alias='maxLocations',ge=1,description='一次返回的位置上限')
    最大结果字符数:int=Field(默认最大结果字符数,alias='maxResultChars',ge=1,description='一次结果最多多少字符')
    超时毫秒:int=Field(默认语言服务器工具超时毫秒,alias='timeoutMs',ge=1,le=定时器延迟上限毫秒,description='一次请求的墙钟上限')

class 语言服务器工具插件:
    '向工具注册表登记 `lsp`'
    依赖=['tools','lsp','systemPrompt','workingDirectory']
    Config=语言服务器工具配置

    def __init__(自身,上下文:上下文,配置值:语言服务器工具配置):
        '记下上下文与已校验配置'
        自身.上下文=上下文
        自身.配置值=配置值

    def 初始化(自身):
        '登记提示段落与 lsp 工具'
        上下文=自身.上下文
        工具配置=自身.配置值
        上下文.systemPrompt.段落(
            'tool:lsp',
            上下文.systemPrompt.获取段落顺序('TOOL_LSP'),#段落顺序在中央登记
            语言服务器提示文本,
        )
        盘符路径=re.compile(r'^/[a-z](?::|%3A)',re.IGNORECASE)#file URI 路径里的视窗盘符
        def 呈现调用函数(操作:str,路径:str,行:int,列:int)->dict:
            '只依赖原始参数，不校验、不触 I/O'
            return {
                'card':'generic',
                'kind':'search',
                'title':'LSP '+str(操作)+' '+str(路径)+':'+str(行)+':'+str(列),
                'locations':[{'path':路径,'line':行}],
            }
        def 渲染(_参数:object,工具结果:dict)->list:
            '按 kind 选择格式化器。工具结果是这次调用返回的 dict'
            if 工具结果['kind']=='locations':
                位置列表=工具结果['locations']
                工作区uri=工具结果['resolvedWorkspaceUri']
                最大位置数=工具配置.最大位置数
                最大结果字符数=工具配置.最大结果字符数
                if len(位置列表)==0:
                    文本=结果限制工具.限制结果('No results.',最大结果字符数,'locations')
                else:
                    展示=位置列表[:最大位置数]
                    省略=len(位置列表)-len(展示)
                    分组={}
                    for 位置 in 展示:
                        文本uri=str(位置['uri'])
                        if 文本uri.startswith('file:') is False:
                            路径=文本uri
                        else:
                            目标=网址工具.解析网址(文本uri)
                            工作区=网址工具.解析网址(str(工作区uri))
                            if 目标 is None or 工作区 is None:
                                路径=文本uri
                            elif 工作区.scheme!='file':
                                路径=文本uri
                            else:
                                工作区路径名=工作区.path or ''
                                目标路径名=目标.path or ''
                                视窗世界=(工作区.hostname or '')!='' or 盘符路径.match(工作区路径名) is not None
                                目标视窗=视窗世界 and ((目标.hostname or '')!='' or 盘符路径.match(目标路径名) is not None)
                                工作区路径=文件路径工具.解析文件路径(工作区,视窗世界)
                                目标路径=文件路径工具.解析文件路径(目标,目标视窗)
                                if 工作区路径 is None or 目标路径 is None:
                                    路径=文本uri
                                elif 视窗世界!=目标视窗:
                                    路径=目标路径
                                else:
                                    if 视窗世界:
                                        基规范=ntpath.normpath(工作区路径)
                                        目规范=ntpath.normpath(目标路径)
                                        基盘,基余=ntpath.splitdrive(基规范)
                                        目盘,目余=ntpath.splitdrive(目规范)
                                        if 基盘.lower()!=目盘.lower():#不同盘没有相对路径
                                            相对=目规范
                                        else:
                                            基段=[路径段 for 路径段 in 基余.split('\\') if 路径段!='']
                                            目段=[路径段 for 路径段 in 目余.split('\\') if 路径段!='']
                                            公共=0
                                            while 公共<len(基段) and 公共<len(目段) and 基段[公共].lower()==目段[公共].lower():#盘内比较忽略大小写
                                                公共+=1
                                            下段=['..']*(len(基段)-公共)+目段[公共:]
                                            if len(下段)==0:
                                                相对=''
                                            else:
                                                相对='\\'.join(下段)
                                    else:
                                        规范基=posixpath.normpath(工作区路径)
                                        规范目=posixpath.normpath(目标路径)
                                        if 规范基==规范目:
                                            相对=''
                                        else:
                                            相对=posixpath.relpath(规范目,规范基)
                                    分隔='\\' if 视窗世界 else '/'
                                    绝对=ntpath.isabs(相对) if 视窗世界 else posixpath.isabs(相对)
                                    在外=相对=='..' or 相对.startswith('..'+分隔) or 绝对
                                    if 相对=='':#同一位置显示成当前目录
                                        渲染='.'
                                    elif 在外:
                                        渲染=目标路径
                                    else:
                                        渲染=相对
                                    if 视窗世界:#模型看见的是正斜杠
                                        路径=渲染.replace('\\','/')
                                    else:
                                        路径=渲染
                        起点=位置['range']['start']
                        if 路径 not in 分组:
                            分组[路径]=[]
                        分组[路径].append(路径+':'+str(起点['line']+1)+':'+str(起点['character']+1))#零基改回一基
                    输出行列表=[]
                    for 条目 in 分组.values():#按首次出现的文件
                        输出行列表.extend(条目)
                    if 省略>0:
                        输出行列表.append('… '+str(省略)+' more location'+('' if 省略==1 else 's')+' omitted (limit '+str(最大位置数)+').')
                    文本=结果限制工具.限制结果('\n'.join(输出行列表),最大结果字符数,'locations')
                return [{'type':'text','text':文本}]
            if 工具结果['kind']=='hover':
                悬停=工具结果['hover']
                最大结果字符数=工具配置.最大结果字符数
                文本='没有悬停信息。' if 悬停 is None else str(悬停['contents'])
                return [{'type':'text','text':结果限制工具.限制结果(文本,最大结果字符数,'hover')}]
            raise ValueError(f'工具结果种类不认识：{工具结果!r}')
        def 执行函数(操作:str,路径:str,行:float,列:float,执行:object)->dict:
            '要求会话工作区，并把一基坐标转成缝的零基坐标'
            if 操作 not in 语言服务器操作列表:
                raise 工具参数错误(['operation 必须是 '+', '.join(语言服务器操作列表)+' 之一'])
            路径文本=str(路径).strip()
            if 路径文本=='':
                raise 工具参数错误(['file_path 必须是非空字符串'])
            行值=坐标校验工具.校验一基坐标(行,'line')
            列值=坐标校验工具.校验一基坐标(列,'character')
            输入=工具查询输入(操作,路径文本,语言服务器位置(行值-1,列值-1))#一基改成缝的零基
            智能体=执行.智能体
            if 智能体 is None:
                工作区根=None
            else:
                工作区根=上下文.workingDirectory.确保目录(智能体)
            if 工作区根 is None:
                raise 语言服务器需要工作区('lsp 工具需要会话工作区的 cwd')
            结果=上下文.lsp.查询(语言服务器查询请求(输入.操作,输入.文件路径,输入.位置,工作区根))
            if type(结果) is 语言服务器定位结果:
                return 结果.转字典()
            if type(结果) is 语言服务器悬停结果:
                return 结果.转字典()
            raise ValueError(f'工具结果种类不认识：{结果!r}')

        @上下文.tools.登记(
            名称='lsp',
            描述='向语言服务器查询精确的代码导航。operation 为 goToDefinition、findReferences、goToImplementation、hover 之一。line 和 character 是从 1 起算的 UTF-16 光标坐标。findReferences 包含声明。',
            渲染=渲染,
            呈现调用=呈现调用函数,
            最长耗时=工具配置.超时毫秒,
        )
        def 查询(
            操作:Annotated[str,线上键('operation'),'goToDefinition、findReferences、goToImplementation 或 hover。'],
            路径:Annotated[str,线上键('file_path'),'要查询的源文件，相对工作区或绝对路径。'],
            行:Annotated[float,线上键('line'),'光标所在行，从 1 起算。'],
            列:Annotated[float,线上键('character'),'光标所在列，从 1 起算的 UTF-16。'],
            *,
            执行,
        )->dict:
            '向语言服务器查询代码导航'
            try:
                return 执行函数(操作,路径,行,列,执行)
            except 语言服务器错误 as 错误:
                语言服务器失败工具.收成语言服务器失败(错误)

        return 查询

default=语言服务器工具插件
