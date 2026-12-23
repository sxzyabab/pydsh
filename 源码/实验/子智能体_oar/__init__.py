'具名的一次性子智能体提供方，背后是 OAR 的默认运行时注册表'
from __future__ import annotations
from collections.abc import Callable as 可调用
from typing import TYPE_CHECKING as 仅类型检查
from dataclasses import dataclass as 数据类
if 仅类型检查:
    from ...依赖.cordis import 上下文
    from .运行 import 运行规格
from ...依赖.schemastery import 字符串字段,数字字段,列表字段,字典字段,复合类型字段,常量字段
from ...子智能体.子智能体 import 无启动能力,计时界限工具
from ...工具.超时 import 定时器延迟上限毫秒
from . import 环境,运行
from .运行 import 启动运行,运行规格,要求默认运行时

__all__=['子智能体_oar插件','配置']

默认提供方名='oar'

运行时字段=字符串字段(最小长度=1)
名称字段=字符串字段(最小长度=1)
环境字段=字典字段(键值结构=(字符串字段(),复合类型字段(字符串字段(),常量字段(None))))
参数字段=列表字段(字符串字段())
超时字段=数字字段(最小=1,最大=定时器延迟上限毫秒)

@数据类(frozen=True)
class 部署配置:
    '校验后的 OAR 提供方部署设置'
    运行时:str
    提供方名:str
    模型:str|None
    力度:str|None
    环境:dict
    启动参数:tuple
    超时毫秒:int|None

def 归一配置(数据:object)->部署配置:
    '补上提供方名、环境和启动参数的默认值'
    #runtime 缺失立刻失败；其余字段补默认
    if 数据 is None:
        数据={}
    if not isinstance(数据,dict):
        raise TypeError('subagent-oar 配置必须是对象')
    if 'runtime' not in 数据:
        raise TypeError('subagent-oar：必须提供 runtime')
    运行时字段.校验数据(数据['runtime'])
    提供方名=默认提供方名 if 'providerName' not in 数据 or 数据['providerName'] is None else 数据['providerName']
    名称字段.校验数据(提供方名)
    模型=数据['model'] if 'model' in 数据 else None
    if 模型 is not None:
        名称字段.校验数据(模型)
    力度=数据['effort'] if 'effort' in 数据 else None
    if 力度 is not None:
        名称字段.校验数据(力度)
    环境=数据['env'] if 'env' in 数据 and 数据['env'] is not None else {}
    环境字段.校验数据(环境)
    启动参数=数据['launchArgs'] if 'launchArgs' in 数据 and 数据['launchArgs'] is not None else []
    参数字段.校验数据(启动参数)
    超时毫秒=数据['timeoutMs'] if 'timeoutMs' in 数据 else None
    if 超时毫秒 is not None:
        超时字段.校验数据(超时毫秒)
    return 部署配置(
        数据['runtime'],提供方名,模型,力度,环境,tuple(启动参数),超时毫秒,
    )

class 配置模式:
    '一个提供方实例的原生运行时选择和部署设置'
    def 校验数据(自身,数据:object=None)->部署配置:
        '加载前归一化。未知运行时要等到应用时才失败'
        return 归一配置(数据)

配置=配置模式()

class oar提供方:
    '不继承父对话的一次性 OAR 提供方'
    def __init__(自身,注册名:str,规格:运行规格):
        '记下注册名、无启动能力和运行规格'
        自身.名称=注册名
        自身.能力=无启动能力
        自身.继承父上下文=False
        自身._规格=规格

    def 启动(自身,请求:object)->object:
        '打开一次原生会话。请求里的工作目录已经由服务解析'
        return 启动运行(请求,自身._规格)

class 子智能体_oar插件:
    '用 OAR 默认注册表里的一个运行时登记提供方'
    依赖=['subagents']
    Config=配置

    def __init__(自身,上下文:上下文,配置值:object=None):
        '记下上下文与原始配置'
        自身.上下文=上下文
        自身.配置值=配置值

    def 初始化(自身):
        '启动时用默认注册表里的运行时登记提供方'
        上下文=自身.上下文
        配置值=自身.配置值
        if isinstance(配置值,部署配置):
            部署=配置值
        else:
            部署=归一配置(配置值)
        运行时=要求默认运行时(部署.运行时)
        超时毫秒=部署.超时毫秒
        提供方名=部署.提供方名
        if 超时毫秒 is not None:
            计时界限工具.断言正有限('subagent-oar','timeoutMs',超时毫秒)
            if 超时毫秒>定时器延迟上限毫秒:
                raise ValueError('subagent-oar：timeoutMs 不能大于 '+str(定时器延迟上限毫秒))
        def 出错(错误:object,停止原因:str):
            '只把安全摘要写进日志。原生原因留在错误对象上'
            if 停止原因!='error':
                return
            上下文.日志.警告('subagent-oar "%s": %s',提供方名,错误)
        规格=运行规格(
            运行时,
            部署.环境,
            部署.启动参数,
            部署.模型,
            部署.力度,
            超时毫秒,
            出错,
        )
        上下文.subagents.登记提供方(oar提供方(提供方名,规格))

default=子智能体_oar插件
