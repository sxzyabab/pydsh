'注册 `sessionStats` 投影单元'
from .投影 import 会话统计投影定义

包名='@deepseek-ai/dsh-session-stats'

__all__=['包名','会话统计插件']

class 会话统计插件:
    '向 sessionProjections 登记 sessionStats 单元'
    依赖=['sessionProjections']

    def __init__(自身,上下文):
        '记下上下文'
        自身.上下文=上下文

    def 初始化(自身):
        上下文=自身.上下文
        上下文.sessionProjections.登记(会话统计投影定义)

default=会话统计插件
