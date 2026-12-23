'''Codex 的导入适配器：定位它的用户级 `config.toml`，读出文件里的 MCP 服务器。'''
from __future__ import annotations
from collections.abc import Callable as 可调用
import os,tomllib

from .导入适配器 import 受阻服务器,条目阻断,字段读取,文件在,是表

__all__=['读取','适配器']

#Codex 桌面应用为它内置的工具写这几类条目
应用条目名=('node_repl','computer-use')


def _是应用命令(命令:str)->bool:
    '带应用条目名的命令是不是跑应用包里的工具。只认 macOS 的那两种写法'
    return '/ChatGPT.app/' in 命令 or (not 命令.startswith('/') and '.app/' in 命令)


def _通用(字段:字段读取)->dict:
    '两种条目共用的两项：开关，以及不在本机跑时的环境名'
    环境=字段.文本('environment_id')
    开关=字段.开关('enabled')
    不在本机=None
    if 环境 is not None and 环境!='local':
        不在本机=环境
    return {'disabled':开关 is False,'elsewhere':不在本机}


def _命令服务器(名称:str,字段:字段读取,命令:str)->dict:
    '一条本地命令条目'
    参数=字段.列表('args')
    工作目录=字段.文本('cwd')
    通用=_通用(字段)
    阻断=条目阻断(字段.不符)
    if 阻断 is None and 名称 in 应用条目名 and _是应用命令(命令):
        阻断={'kind':'app-entry'}
    if 阻断 is None and 通用['elsewhere'] is not None:
        阻断={'kind':'environment','detail':通用['elsewhere']}
    if 阻断 is not None:
        return 受阻服务器(名称,None,阻断)
    return {'name':名称,'project':None,'disabled':通用['disabled'],'transport':'stdio',
        'command':命令,'args':参数,'cwd':'' if 工作目录 is None else 工作目录}


def _远端服务器(名称:str,字段:字段读取,网址:str)->dict:
    '一条远端条目'
    通用=_通用(字段)
    阻断=条目阻断(字段.不符)
    if 阻断 is None and 通用['elsewhere'] is not None:
        阻断={'kind':'environment','detail':通用['elsewhere']}
    if 阻断 is not None:
        return 受阻服务器(名称,None,阻断)
    return {'name':名称,'project':None,'disabled':通用['disabled'],'transport':'streamable-http','url':网址}


def 读取(文本:str)->list:
    '读出一个 `config.toml` 里 `mcp_servers` 的全部条目'
    文档=tomllib.loads(文本)
    服务器表=文档['mcp_servers'] if 'mcp_servers' in 文档 else {}
    if not 是表(服务器表):
        raise TypeError('mcp_servers 不是表')
    结果=[]
    for 名称,条目 in 服务器表.items():
        if not 是表(条目):
            结果.append(受阻服务器(名称,None,{'kind':'entry','detail':'mcp_servers.'+名称}))
            continue
        字段=字段读取(条目)
        命令=字段.文本('command')
        if 命令 is not None:
            结果.append(_命令服务器(名称,字段,命令))
            continue
        网址=字段.文本('url')
        if 网址 is not None:
            结果.append(_远端服务器(名称,字段,网址))
            continue
        原因=字段.不符 if 字段.不符 is not None else 'command'
        结果.append(受阻服务器(名称,None,{'kind':'entry','detail':原因}))
    return 结果


def 定位(读取变量:可调用,主目录:str)->str:
    '用户级配置文件的位置。`CODEX_HOME` 指到哪就放哪，否则放主目录下的 .codex'
    return 文件在(读取变量('CODEX_HOME'),os.path.join(主目录,'.codex'),'config.toml')


适配器={'种类':'codex','定位':定位,'读取':读取}
