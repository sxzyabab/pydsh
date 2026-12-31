'把一份 Claude Code 模组的 register 包成 DSH 插件'
from __future__ import annotations
lazy from collections.abc import Callable as 可调用
lazy from typing import TYPE_CHECKING as 仅类型检查,Annotated
lazy from pydantic import BaseModel,ConfigDict,Field,RootModel
if 仅类型检查:
    from ...依赖.cordis import 上下文

选项值=Annotated[str|int|float|bool|list[str],Field(description='字符串、数字、布尔或字符串列表')]


class 模组配置(RootModel[dict[str,选项值]]):
    '模组 options：键任意，值只能是选项值。缺省是空对象'
    model_config=ConfigDict(frozen=True)#RootModel 不接受 extra

def 定义模组(规格:dict)->object:
    '包成插件。组合里的 config 叠在 userConfig 上，成为 register 收到的 options'
    用户配置=dict(规格['userConfig']) if isinstance(规格.get('userConfig'),dict) else {}
    定义={'name':规格['name'],'options':dict(用户配置),'register':规格['register']}
    if 规格.get('version') is not None:
        定义['version']=规格['version']
    if 规格.get('root') is not None:
        定义['root']=规格['root']
    插件名='claude-code-mod-'+规格['name']

    def 应用(上下文:上下文,配置值:模组配置|None=None)->可调用:
        '挂上这份模组。register 抛错就让这次挂载失败，拆除器由桥返回'
        合并=dict(用户配置)
        if 配置值 is not None:
            合并.update(配置值.root)
        挂上={**定义,'options':dict(合并)}
        return 上下文.claudeCodeMods.添加(挂上)

    class 模组插件:
        'Cordis 按属性读取的插件对象'
        name=插件名
        依赖=['claudeCodeMods']#等桥服务
        Config=模组配置
        definition=定义#测试与桥读取的定义
        apply=应用

    return 模组插件()

__all__=['定义模组','模组配置']
