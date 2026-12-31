'全提示词模型标题提供方'
from __future__ import annotations
lazy from typing import TYPE_CHECKING as 仅类型检查
lazy from ...会话.会话标题_llm import 会话标题模型策略,会话标题模型配置模式
lazy from ...模型后端.辅助模型 import 辅助模型工具,任务声明
if 仅类型检查:
    from ...依赖.cordis import 上下文

包名='@deepseek-ai/dsh-session-title-all-prompts-llm'
__all__=['包名','会话标题_全提示词_llm插件']


class 会话标题_全提示词_llm插件:
    '登记 all-prompts 自动模式提供方'
    依赖=['sessionTitle','llm','sessions']
    Config=会话标题模型配置模式

    def __init__(自身,上下文:上下文,配置值:会话标题模型配置模式):
        '记下上下文与已校验配置'
        自身.上下文=上下文
        自身.配置值=配置值

    def 初始化(自身):
        '按已校验配置登记提供方，选消息策略即全部人类消息'
        上下文=自身.上下文
        槽位=辅助模型工具.绑定槽位(上下文,任务声明(
            'session-title','会话标题','auxiliary','lowest',
            'auxiliary-model-session-title',
        ))
        会话标题模型策略.登记会话标题模型提供方(上下文,自身.配置值.转配置值(),'session-title-all-prompts-llm','all-prompts',
            会话标题_全提示词_llm插件.返回全部消息,槽位)

    @staticmethod
    def 返回全部消息(消息列表:list)->list:
        '全部人类消息都参与标题生成'
        return 消息列表

default=会话标题_全提示词_llm插件
