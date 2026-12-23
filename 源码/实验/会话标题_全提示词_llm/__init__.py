'全提示词模型标题提供方'
from __future__ import annotations
from typing import TYPE_CHECKING as 仅类型检查
from ...会话.会话标题_llm import 会话标题模型策略,会话标题模型配置模式
if 仅类型检查:
    from ...依赖.cordis import 上下文

包名='@deepseek-ai/dsh-session-title-all-prompts-llm'
__all__=['包名','会话标题_全提示词_llm插件','配置']

配置=会话标题模型配置模式()

class 会话标题_全提示词_llm插件:
    '登记 all-prompts 自动模式提供方'
    依赖=['sessionTitle','llm','sessions']
    Config=配置

    def __init__(自身,上下文:上下文,配置值:object=None):
        '记下上下文与原始配置'
        自身.上下文=上下文
        自身.配置值=配置值

    def 初始化(自身):
        '按原始配置登记提供方，选消息策略即全部人类消息'
        上下文=自身.上下文
        配置值=自身.配置值
        会话标题模型策略.登记会话标题模型提供方(上下文,配置值,'session-title-all-prompts-llm','all-prompts',
            会话标题_全提示词_llm插件.返回全部消息)

    @staticmethod
    def 返回全部消息(消息列表:list)->list:
        '全部人类消息都参与标题生成'
        return 消息列表

default=会话标题_全提示词_llm插件
