'注册 `turnOutline` 投影单元'
from .投影 import 轮次大纲投影定义

包名='@deepseek-ai/dsh-session-turn-outline'

__all__=['包名','会话回合大纲插件','轮次大纲投影定义']

class 会话回合大纲插件:
    '向 sessionProjections 登记 turnOutline 单元'
    依赖=['sessionProjections']

    def __init__(自身,上下文):
        '记下上下文'
        自身.上下文=上下文

    def 初始化(自身):
        上下文=自身.上下文
        上下文.sessionProjections.登记(轮次大纲投影定义)

default=会话回合大纲插件
