'一条预设声明：把子插件列表交给注册表，不接管正在用旧修订的智能体'
from __future__ import annotations
lazy from collections.abc import Callable as 可调用
lazy from typing import TYPE_CHECKING as 仅类型检查
lazy from typing import Any
lazy from pydantic import BaseModel,ConfigDict,Field
lazy from ...依赖.loader import 标记为组插件
lazy from ...预设.智能体预设注册表 import 预设声明
if 仅类型检查:
    from ...依赖.cordis import 上下文

__all__=['智能体预设','预设行配置']


class 预设行配置(BaseModel):
    '一条预设声明行。id 必填，plugins 交给注册表校验结构'
    model_config=ConfigDict(extra='forbid',populate_by_name=True,frozen=True)
    id:str=Field(min_length=1,description='预设身份，也是作用域与诊断里的名字')
    name:str|None=Field(None,description='展示名，发布它就不走界面词典')
    description:str|None=Field(None,description='界面上的说明')
    order:float|None=Field(None,description='名册次序，缺席排最后')
    plugins:list[Any]=Field(description='子插件行，结构由注册表校验')


class 智能体预设:
    '把本行的子插件配置登记到预设注册表'
    依赖=['agentPresets']
    Config=预设行配置

    def __init__(自身,上下文:上下文,配置值:预设行配置):
        '记下上下文与配置'
        自身.上下文=上下文
        自身.配置=预设声明.从原始(配置值.model_dump(by_alias=True,exclude_none=True))

    def 初始化(自身):
        '登记本行。注销器交给副作用表，纤程拆除时撤回这条声明'
        def 登记()->可调用:
            '登记声明，返回注册表给的注销器'
            return 自身.上下文.agentPresets.注册预设(自身.配置)
        自身.上下文.副作用(登记,'agent-preset.register()')

标记为组插件(智能体预设)#配置是插件行列表，保持字面量，不做表达式插值
default=智能体预设
