'''面向模型的 pwsh 工具。本构建没有登记 shell 后端，每次调用当场返回禁用提示，不启动进程。
'''
from __future__ import annotations
from typing import TYPE_CHECKING as 仅类型检查
from ...依赖.schemastery import 字符串字段
from ...内核.工具 import 工具定义工具
from .异常 import 持久命令错误
if 仅类型检查:
    from ...依赖.cordis import 上下文
    from ...内核.工具 import 工具执行

__all__=['powershell持久化插件','配置']

默认描述='在持久的 PowerShell shell 里运行命令。状态，包括当前目录和已导出的环境变量，会在这个智能体的各次调用之间保留。'#默认描述仍写持久 shell；模型实际看到的可用性只在禁用提示里
禁用提示='pwsh 工具已禁用：本构建没有登记 shell 后端，因此无法执行任何命令。不要重试；请改用文件、搜索和编辑工具。'

配置={#shell 字段已随 PTY 后端去掉，这里只留描述
    'description':字符串字段(默认值=默认描述),
}


def 渲染(_参数:dict,结果文本:str)->list:
    '原样文本块'
    return [{'type':'text','text':结果文本}]


def 登记持久命令(上下文:上下文,配置值:dict):
    '注册面向模型的 pwsh 工具。执行体一律抛禁用错误，不接任何执行环境'
    def 执行(参数:dict,执行上下文:工具执行)->str:
        '一律抛出禁用错误'
        raise 持久命令错误(禁用提示)

    def 呈现调用(参数:dict)->dict:
        '调用卡片标题是命令'
        return {'card':'terminal','title':参数['command']}

    上下文.tools.登记(工具定义工具.定义工具({
        'name':'pwsh',
        'description':配置值['description'],
        'parameters':{
            'command':{
                'type':'string',
                'required':True,
                'description':'要运行的 PowerShell 命令。命令里优先使用相对路径。',
            },
        },
        'output':{
            'schema':{'type':'string'},
            'render':渲染,
        },
        'execute':执行,
        'presentCall':呈现调用,
    }))


class powershell持久化插件:
    '注册一个 pwsh 工具；本构建下它只回答禁用提示'
    依赖=['tools']#不依赖 terminals，也不再依赖工作目录
    Config=配置

    def __init__(自身,上下文:上下文,配置值:dict|None=None):
        '记下上下文与原始配置'
        自身.上下文=上下文
        自身.配置值=配置值

    def 初始化(自身):
        '校验配置并登记工具'
        配置值=自身.配置值
        if 配置值 is None:
            配置值={}
        描述=配置值['description'] if 'description' in 配置值 and 配置值['description'] is not None else 默认描述
        if len(描述.strip())==0:
            raise 持久命令错误('tool-pwsh-persistent：description 不能为空')
        登记持久命令(自身.上下文,{'description':描述})


default=powershell持久化插件
