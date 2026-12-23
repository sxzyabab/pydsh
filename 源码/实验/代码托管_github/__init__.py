'为代码托管注册表登记 GitHub 提供方，通过宿主上的 GitHub CLI 读取拉取请求'
from __future__ import annotations
from typing import TYPE_CHECKING as 仅类型检查
import json,re
from dataclasses import dataclass as 数据类
from ...工具.超时 import 定时器延迟上限毫秒
from ...基础设施.通用工具 import 是否整值数
from .命令行 import 建立运行器
from .提供方 import 做成字典
from . import (
    网址,
    查询,
    评审,
    命令行,
    提供方,
)
if 仅类型检查:
    from ...依赖.cordis import 上下文

__all__=['代码托管_github插件','配置']

默认命令='gh'
默认宿主=['github.com']
默认超时毫秒=30000
默认输出字节=8388608
宿主正则=re.compile(r'^[a-z0-9]([a-z0-9-]*[a-z0-9])?(\.[a-z0-9]([a-z0-9-]*[a-z0-9])?)*(:[0-9]+)?$',re.I)

@数据类(frozen=True)
class github配置:
    '校验后的 GitHub 提供方部署设置'
    命令:str
    宿主:tuple
    超时毫秒:int
    最大输出字节:int

def 读取字段(数据:dict,字段名:str,缺省:object)->object:
    '缺席用缺省。显式给出的值交给后面的校验'
    if 字段名 not in 数据:
        return 缺省
    return 数据[字段名]

class 配置模式:
    'gh 可执行文件、服务的宿主，以及单次调用的时限和输出上限'
    def 校验数据(自身,数据:dict|None=None)->github配置:
        '补上默认值。空命令、空宿主、非法宿主名和越界限额在加载时拒绝'
        if 数据 is None:
            数据={}
        if not isinstance(数据,dict):
            raise TypeError('forge-github 配置必须是对象')
        命令=读取字段(数据,'ghCommand',默认命令)
        if not isinstance(命令,str) or len(命令.strip())==0:
            raise ValueError('forge-github：ghCommand 不能为空')
        宿主=读取字段(数据,'hosts',默认宿主)
        if not isinstance(宿主,list) or len(宿主)==0:
            raise ValueError('forge-github：hosts 必须至少列出一个主机')
        for 一项 in 宿主:
            if not isinstance(一项,str) or 宿主正则.fullmatch(一项) is None:
                raise ValueError('forge-github: invalid host '+json.dumps(一项,ensure_ascii=False))
        超时=读取字段(数据,'timeoutMs',默认超时毫秒)
        if not 是否整值数(超时) or 超时<=0 or 超时>定时器延迟上限毫秒:
            raise ValueError('forge-github：timeoutMs 必须是不大于 '+str(定时器延迟上限毫秒)+' 的正整数')
        上限=读取字段(数据,'maxOutputBytes',默认输出字节)
        if not 是否整值数(上限) or 上限<=0:
            raise ValueError('forge-github：maxOutputBytes 必须是正整数')
        return github配置(命令,tuple(宿主),int(超时),int(上限))

配置=配置模式()

class 代码托管_github插件:
    '校验配置后向代码托管注册 GitHub 提供方'
    依赖=['forge']
    Config=配置

    def __init__(自身,上下文:上下文,配置值:dict|None=None):
        '记下上下文与原始配置'
        自身.上下文=上下文
        自身.配置值=配置值

    def 初始化(自身):
        上下文=自身.上下文
        配置值=自身.配置值
        部署配置=配置.校验数据(配置值)
        上下文.forge.注册(做成字典(建立运行器(部署配置),部署配置.宿主,部署配置.最大输出字节))

default=代码托管_github插件
