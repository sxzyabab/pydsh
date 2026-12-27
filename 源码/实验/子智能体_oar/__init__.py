'具名的一次性子智能体提供方，背后是 OAR 的默认运行时注册表'
from __future__ import annotations
from collections.abc import Callable as 可调用
from typing import TYPE_CHECKING as 仅类型检查
from pydantic import BaseModel,ConfigDict,Field
if 仅类型检查:
    from ...依赖.cordis import 上下文
    from .运行 import 运行规格
from ...子智能体.子智能体 import 无启动能力,计时界限工具
from ...工具.超时 import 定时器延迟上限毫秒
from . import 环境,运行
from .运行 import 启动运行,运行规格,要求默认运行时

__all__=['子智能体_oar插件','部署配置']

默认提供方名='oar'


class 部署配置(BaseModel):
    'OAR 提供方的部署设置。runtime 必填，未知键拒绝'
    model_config=ConfigDict(extra='forbid',populate_by_name=True,frozen=True)
    运行时:str=Field(alias='runtime',min_length=1,description='OAR 默认注册表里的运行时名')
    提供方名:str=Field('oar',alias='providerName',min_length=1,description='登记到 subagents 的提供方名')
    模型:str|None=Field(None,alias='model',min_length=1,description='运行时模型')
    力度:str|None=Field(None,alias='effort',min_length=1,description='推理力度')
    环境:dict[str,str|None]=Field(default_factory=dict,alias='env',description='运行时环境变量')
    启动参数:tuple[str,...]=Field((),alias='launchArgs',description='运行时的启动参数')
    超时毫秒:int|None=Field(None,alias='timeoutMs',ge=1,le=定时器延迟上限毫秒,description='一次运行的上限')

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
    Config=部署配置

    def __init__(自身,上下文:上下文,配置值:部署配置):
        '记下上下文与已校验配置'
        自身.上下文=上下文
        自身.配置值=配置值

    def 初始化(自身):
        '启动时用默认注册表里的运行时登记提供方'
        上下文=自身.上下文
        部署=自身.配置值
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
