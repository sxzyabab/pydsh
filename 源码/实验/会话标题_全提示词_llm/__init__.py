'全提示词模型标题提供方'
from ...会话.会话标题_llm import 登记会话标题模型提供方,会话标题模型配置模式

包名='@deepseek-ai/dsh-session-title-all-prompts-llm'
配置=会话标题模型配置模式

__all__=['包名','会话标题_全提示词_llm插件','配置']

def 返回全部消息(消息列表):
    '返回全部人类消息'
    return 消息列表

class 会话标题_全提示词_llm插件:
    '登记 all-prompts 自动模式提供方'
    依赖=['sessionTitle','llm','sessions']
    Config=配置

    def __init__(自身,上下文,配置值=None):
        '记下上下文与原始配置'
        自身.上下文=上下文
        自身.配置值=配置值

    def 初始化(自身):
        上下文=自身.上下文
        配置值=自身.配置值
        登记会话标题模型提供方(上下文,配置值,'session-title-all-prompts-llm','all-prompts',返回全部消息)

default=会话标题_全提示词_llm插件
