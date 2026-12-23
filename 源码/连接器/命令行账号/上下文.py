'把 CLI 绝对路径写进系统提示的运行时上下文'
from __future__ import annotations
import json,os,sys
from collections.abc import Callable as 可调用
from typing import TYPE_CHECKING as 仅类型检查
from dataclasses import dataclass as 数据类
if 仅类型检查:
    from ...依赖.cordis import 上下文

__all__=['命令行描述','路径上下文字本','登记路径上下文']

插件cli顺序=220#PLUGIN_CLIS


@数据类(frozen=True)
class 命令行描述:
    '一条第三方 CLI 的产品名、程序名与绝对路径'
    产品:str
    程序:str
    可执行:str
    脚本:bool=False
    就绪:object=None


def 路径上下文字本(命令行:命令行描述,平台:str|None=None)->str:
    '按宿主 shell 方言写绝对路径说明'
    if 平台 is None:
        平台=sys.platform
    产品=命令行.产品
    程序=命令行.程序
    可执行=命令行.可执行
    if 平台=='win32':
        引号="'"+可执行.replace("'","''")+"'"
        行=[产品+' CLI：用调用运算符按绝对路径运行 `'+程序+'`，& '+引号+'；裸名称可能解析到另一份安装，或解析不到。']
        if 命令行.脚本:
            前缀=os.path.dirname(可执行)+';'
            行.append(产品+' 技能里的脚本按名称调用 `'+程序+'`；只在运行这些脚本的命令开头写 $env:PATH = '+"'"+前缀.replace("'","''")+"'"+' + $env:PATH，不要自己按名称运行 `'+程序+'`。')
        return '\n'.join(行)
    行=[产品+' CLI：按绝对路径运行 `'+程序+'` '+json.dumps(可执行,ensure_ascii=False)+'；裸名称可能解析到另一份安装，或解析不到。']
    if 命令行.脚本:
        前缀=os.path.dirname(可执行)+':$PATH'
        行.append(产品+' 技能里的脚本按名称调用 `'+程序+'`；只给运行这些脚本的命令加上前缀 PATH='+json.dumps(前缀,ensure_ascii=False)+'，不要 export PATH，也不要自己按名称运行 `'+程序+'`。')
    return '\n'.join(行)

def 登记路径上下文(上下文:上下文,名:str,命令行:命令行描述)->object:
    '登记 required 运行时上下文；返回拆除器'
    文本=路径上下文字本(命令行)
    就绪=命令行.就绪
    def 取文本()->str:
        if 就绪 is not None and not 就绪():
            return ''
        return 文本
    return 上下文.systemPrompt.上下文({
        'name':名,
        'order':插件cli顺序,
        'required':True,
        'interpolate':False,
        'text':文本 if 就绪 is None else 取文本,
    })
