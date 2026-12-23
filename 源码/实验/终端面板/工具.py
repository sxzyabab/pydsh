'只读地列出用户自己打开的侧栏终端'
from __future__ import annotations
from typing import TYPE_CHECKING as 仅类型检查
from ...内核.工具 import 工具定义工具
from ...会话.工具_会话控制 import 工具上下文不可用错误
if 仅类型检查:
    from ...依赖.cordis import 上下文
    from ...内核.工具 import 工具执行
    from ...api.终端控制器 import 终端控制器插件
__all__=['登记用户终端工具']

子智能体拒绝='子智能体不能读取用户的终端，那些终端属于主对话；请把需要的内容报告给主智能体。'

def 渲染列表(终端列表:list)->str:
    '一条终端一行'
    if len(终端列表)==0:
        return '(没有用户终端)'
    行=[]
    for 终端 in 终端列表:
        标题=终端.get('title') or ''
        目录=终端.get('cwd') or ''
        状态=终端.get('state') or 'unknown'
        行.append(str(终端.get('id'))+' · '+标题+' · '+目录+' · '+状态)
    return '\n'.join(行)

def 登记用户终端工具(上下文:上下文,控制器:终端控制器插件):
    'user_terminal_list 读控制器的清单。屏幕读取不在这份元数据上'

    def 执行(参数:dict,执行上下文:工具执行)->dict:
        '子智能体看不见用户旁边的终端'
        智能体=执行上下文.智能体
        if 智能体 is None:
            raise 工具上下文不可用错误('用户终端工具需要一个发起调用的智能体')
        头=智能体.session.请求头() if hasattr(智能体.session,'请求头') else None
        if isinstance(头,dict) and 头.get('origin')=='subagent':
            raise 工具上下文不可用错误(子智能体拒绝)
        return {'text':渲染列表(控制器.list(智能体.id))}

    def 渲染(_参数:object,值:dict)->list:
        '清单文本'
        return [{'type':'text','text':值['text']}]

    上下文.tools.登记(工具定义工具.定义工具({
        'name':'user_terminal_list',
        'description':'列出用户在这次对话里打开的终端。从这里读不到它们的屏幕。',
        'parameters':{},
        'output':{
            'schema':{
                'type':'object',
                'additionalProperties':False,
                'properties':{'text':{'type':'string','required':True}},
            },
            'render':渲染,
        },
        'execute':执行,
    }))
