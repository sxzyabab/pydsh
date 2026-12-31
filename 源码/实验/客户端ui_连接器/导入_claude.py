'''Claude Code 的导入适配器：定位它的 `.claude.json`，读出文件里的 MCP 服务器。'''
from __future__ import annotations
lazy from collections.abc import Callable as 可调用
lazy import json

lazy from .导入适配器 import 适配器工具,字段读取

__all__=['claude导入工具','适配器']

#Claude Code 读作 streamable HTTP 的那几个 type
远端类型=('http','streamable-http')


class claude导入工具:
    '读 Claude Code 的配置文件并定位它'

    @staticmethod
    def 表在(属主:dict,键:str)->dict:
        '字段上的那张表。字段缺席或为 null 时是空表，不是表就抛'
        值=属主[键] if 键 in 属主 else None
        if 值 is None:
            return {}
        if not 适配器工具.是表(值):
            raise TypeError(键+' 不是对象')
        return 值

    @staticmethod
    def 服务器(名称:str,条目:object,项目:str|None,已停用:bool)->dict:
        '读一条条目。项目是本地作用域所属的项目目录'
        if not 适配器工具.是表(条目):
            return 适配器工具.受阻服务器(名称,项目,{'kind':'entry','detail':'mcpServers.'+名称})
        字段=字段读取(条目)
        #没有 type 的条目按命令读
        种类=字段.文本('type')
        if 种类 is None:
            种类='stdio'
        命令=字段.文本('command')
        网址=字段.文本('url')
        if 种类=='stdio':
            参数=字段.列表('args')
            不符=字段.不符
            if 命令 is None or 不符 is not None:
                #带 url 却没有 type 的条目，缺的是 type
                if 不符 is not None:
                    原因=不符
                elif 网址 is None:
                    原因='command'
                else:
                    原因='type'
                return 适配器工具.受阻服务器(名称,项目,{'kind':'entry','detail':原因})
            #本地作用域的命令在自己的项目目录里跑
            工作目录=项目 if 项目 is not None else ''
            return {'name':名称,'project':项目,'disabled':已停用,'transport':'stdio',
                'command':命令,'args':参数,'cwd':工作目录}
        if 种类 not in 远端类型:
            return 适配器工具.受阻服务器(名称,项目,{'kind':'transport','detail':种类})
        不符=字段.不符
        if 网址 is None or 不符 is not None:
            原因=不符 if 不符 is not None else 'url'
            return 适配器工具.受阻服务器(名称,项目,{'kind':'entry','detail':原因})
        return {'name':名称,'project':项目,'disabled':已停用,'transport':'streamable-http','url':网址}

    @staticmethod
    def 读取(文本:str)->list:
        '读出一个 `.claude.json` 里的全部服务器。先用户作用域，再各项目的本地作用域'
        文档=json.loads(文本)
        if not 适配器工具.是表(文档):
            raise TypeError('文档不是对象')
        用户=[]
        for 名称,条目 in claude导入工具.表在(文档,'mcpServers').items():
            用户.append(claude导入工具.服务器(名称,条目,None,False))
        本地=[]
        项目表=claude导入工具.表在(文档,'projects')
        for 项目 in 项目表:
            设置=claude导入工具.表在(项目表,项目)
            #`/mcp` 面板把用户为这个项目停掉的服务器记在这里
            停用表=设置['disabledMcpServers'] if 'disabledMcpServers' in 设置 else None
            for 名称,条目 in claude导入工具.表在(设置,'mcpServers').items():
                已停用=isinstance(停用表,list) and 名称 in 停用表
                本地.append(claude导入工具.服务器(名称,条目,项目,已停用))
        return 用户+本地

    @staticmethod
    def 定位(读取变量:可调用,主目录:str)->str:
        '用户级配置文件的位置。`CLAUDE_CONFIG_DIR` 指到哪就放哪，否则放主目录'
        return 适配器工具.文件在(读取变量('CLAUDE_CONFIG_DIR'),主目录,'.claude.json')


适配器={'种类':'claude-code','定位':claude导入工具.定位,'读取':claude导入工具.读取}
