'''技能工具在边界的失败。

领域失败没有码。离开执行函数时从类型映射成已经落盘的 name 与 code。
技能名不合法记 ToolArgsError，其余登记过的种类记 SkillError'''
from __future__ import annotations
lazy from ...模型后端.llm import harness错误
lazy from ..技能 import 技能错误,技能定义非法,技能未找到,技能不可调用

__all__=['工具技能错误','技能工具失败','收成技能失败']

_失败码表=(
    (技能未找到,'SKILL_NOT_FOUND'),
    (技能不可调用,'SKILL_NOT_MODEL_INVOCABLE'),
    (技能定义非法,'SKILL_INVALID_DEFINITION'),
)


class 工具技能错误(ValueError):
    '技能名或工具配置不合法，改了就能过'

class 技能工具失败(harness错误):
    '技能失败在工具结果上的投影，保留 name 与 code'
    def __init__(自身,消息:str,码:str,名字:str):
        '码和名字来自领域类型，或本层判定这是参数错误'
        super().__init__(消息,码)
        自身.name=名字

def 取技能失败码(错误:object)->str|None:
    '把技能失败映射成工具结果里的稳定码。没登记的类型返回 None'
    for 类型,码 in _失败码表:
        if isinstance(错误,类型):
            return 码
    return None

def 收成技能失败(错误:object):
    '执行函数出口。没登记的领域类型原样再抛'
    if isinstance(错误,工具技能错误):
        raise 技能工具失败(str(错误),'INVALID_ARGS','ToolArgsError') from 错误
    if isinstance(错误,技能错误):
        码=取技能失败码(错误)
        if 码 is None:
            raise 错误
        raise 技能工具失败(str(错误),码,'SkillError') from 错误
    raise 错误
