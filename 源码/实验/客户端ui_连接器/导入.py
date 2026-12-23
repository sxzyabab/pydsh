'''读取导入会用到的那几个配置文件，并决定表单能收下每台服务器的哪一部分。'''
from __future__ import annotations
from collections.abc import Callable as 可调用
import os
import re

from .表单 import 服务器草稿,校验草稿
from . import 导入_claude,导入_codex

__all__=[
    '读取来源','目录存在表','候选','显示路径',
]

#按扫描给出文件的顺序排的适配器
适配器表=(导入_codex.适配器,导入_claude.适配器)
表达式模式=re.compile(r'\$\{[^}]*\}')


def 显示路径(路径:str,主目录:str)->str:
    '给人看的路径。主目录之下的用 ~ 打头，界面上不出现本机的家目录绝对路径'
    绝对=os.path.abspath(路径)
    家=os.path.abspath(主目录)
    if 绝对==家:
        return '~'
    if 绝对.startswith(家+os.sep):
        return '~'+os.sep+os.path.relpath(绝对,家)
    return os.path.basename(绝对)


def _阻断(草稿:服务器草稿)->dict|None:
    '表单收不下的地方。参数里的空项与首尾空白表单存不下，算条目本身的问题'
    if any(行=='' or 行!=行.strip() for 行 in 草稿.参数.split('\n') if 行!=''):
        return {'kind':'entry','detail':'args'}
    #管理器把这些文本里的 ${…} 当凭据引用展开，导入写不出这种引用
    for 文本 in [草稿.命令,草稿.参数,草稿.工作目录,草稿.网址]:
        if 表达式模式.search(文本) is not None:
            return {'kind':'template'}
    问题=校验草稿(草稿,())
    if len(问题)>0:
        return {'kind':'draft','problems':tuple(问题)}
    return None


def 候选(找到:dict)->dict:
    '决定表单能收下一台被找到的服务器哪一部分：一份只带名称与地址的草稿，或阻断原因'
    if 'blocked' in 找到:
        return 找到
    if 找到['transport']=='stdio':
        草稿=服务器草稿(
            名称=找到['name'],传输='stdio',命令=找到['command'],
            参数='\n'.join(找到['args']),工作目录=找到['cwd'],
        )
    else:
        草稿=服务器草稿(名称=找到['name'],网址=找到['url'])
    阻断=_阻断(草稿)
    项={'name':找到['name'],'project':找到['project'],'disabled':找到['disabled']}
    if 阻断 is not None:
        项['blocked']=阻断
        return 项
    项['draft']=草稿
    return 项


def _读一份(适配器:dict,路径:str)->dict:
    '读一个文件。缺席、读不了、解析不了各是一种状态'
    try:
        文件=open(路径,'r',encoding='utf-8')
        try:
            文本=文件.read()
        finally:
            文件.close()
    except FileNotFoundError:
        return {'state':'missing'}
    except OSError:
        return {'state':'unreadable','reason':'access'}
    try:
        找到=适配器['读取'](文本)
    except (ValueError,TypeError):
        #解析器的消息会引到文件原文，原文可能有密钥，所以失败原因只记成解析不了
        return {'state':'unreadable','reason':'syntax'}
    return {'state':'read','servers':[候选(项) for 项 in 找到]}


def 读取来源(读取变量:可调用,主目录:str)->list:
    '读每台工具的文件，按工具的先后交回。读本身不因某个文件失败而抛出'
    结果=[]
    for 适配器 in 适配器表:
        路径=适配器['定位'](读取变量,主目录)
        结果.append({'种类':适配器['种类'],'路径':路径,'reading':_读一份(适配器,路径)})
    return 结果


def 目录存在表(路径列:list)->set:
    '这些路径里哪些是目录。看不成的路径算不存在，与目录已删掉同样处理'
    存在=set()
    for 路径 in dict.fromkeys(路径列):
        if os.path.isdir(路径):
            存在.add(路径)
    return 存在
