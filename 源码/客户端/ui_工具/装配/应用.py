'''工具界面装配。调用树一个入口，其余工具落到通用行，只有提问与待办要单独登记。'''
from __future__ import annotations
lazy from typing import TYPE_CHECKING as 仅类型检查
lazy from ..模型.槽名 import 槽名聊天节点,槽名工具调用视图,槽名工具调用图片
lazy from ..模型.待办差异 import 待办工具名
lazy from ..行.工具调用树 import 工具调用树
lazy from ..行.提问行 import 提问行
lazy from ..行.待办行 import 待办行
lazy from ..异常 import 工具界面错误
lazy from .待办历史 import 待办历史工具,待办历史目标
if 仅类型检查:
    from ....依赖.cordis import 上下文

__all__=['工具界面插件']

调用树键='tool-call'
提问工具名='ask_user_question'
会话不可用前缀='ui-tools: session "'
会话不可用后缀='" is unavailable'
提问面名='userQuestions'
收件面名='inbox'


class 工具界面插件:
    '登记调用树、提问行与待办行。其余工具名不需要登记'
    依赖=['slots','dshHomePath','uiConversation']
    可选依赖=['userQuestionPanels']#ui_用户提问 提供，本插件可能先起来

    def __init__(自身,上下文:上下文,配置值:object=None):
        '记下上下文与原始配置'
        自身.上下文=上下文
        自身.配置值=配置值

    def 初始化(自身):
        '按调用树、提问行、待办行的顺序登记'
        上下文=自身.上下文
        自身.登记调用树(上下文)
        自身.登记提问行(上下文)
        自身.登记待办行(上下文)

    ################################ 宿主事实 ################################

    @staticmethod
    def 取宿主(上下文:上下文)->dict:
        '宿主事实。本进程就是宿主，这两个值不随会话变化'
        家=上下文.dshHomePath
        if callable(家):
            家=家()
        return {'home':家,'isLoopback':True}

    @staticmethod
    def 要求绑定(上下文:上下文,会话标识:object)->object:
        '要这一会话的绑定。拿不到就当场炸，不许静默跳过'
        绑定=上下文.sessions.binding(会话标识)
        if 绑定 is None:
            raise 工具界面错误(
                会话不可用前缀+str(会话标识)+会话不可用后缀)
        return 绑定

    ################################ 调用树 ################################

    @classmethod
    def 登记调用树(类,上下文:上下文):
        '登记调用树，并声明按键子槽'

        def 工具注入(*位置参数:object)->dict:
            '宿主事实是常量，注入面直接给值'
            return {'宿主信息':类.取宿主(上下文)}

        def 登记()->object:
            '按 tool-call 登记，子槽是按键作用域的'
            return 上下文.slots.register({
                'name':槽名聊天节点,
                'key':调用树键,
                'children':{
                    槽名工具调用视图:{'kind':'keyed','scope':'session'},
                    槽名工具调用图片:{'kind':'single','scope':'session'},
                },
                'inject':工具注入,
            },工具调用树)
        上下文.slots.inject(槽名聊天节点,登记)

    ################################ 提问行 ################################

    @classmethod
    def 登记提问行(类,上下文:上下文):
        '登记 ask_user_question。面板在点击时再读'

        def 登记()->object:
            '注入本会话的投影与面板动作'

            def 注入(会话标识:object,*位置参数:object)->dict:
                '投影直接交服务的读订方法，面板动作要带会话标识'
                绑定=类.要求绑定(上下文,会话标识)
                提问面=绑定.session.projections.面(提问面名)
                收件面=绑定.session.projections.面(收件面名)

                def 揭示(调用标识:object)->object:
                    '把面板放回输入框。面板由 ui_用户提问 提供，可能还没起来'
                    面板=上下文.userQuestionPanels
                    if 面板 is None:
                        return False
                    return 面板.reveal(会话标识,调用标识)

                def 复核(调用标识:object,记录:dict)->object:
                    '打开只读记录'
                    面板=上下文.userQuestionPanels
                    if 面板 is None:
                        return False
                    return 面板.review(会话标识,调用标识,记录)

                return {
                    'revealPanel':揭示,
                    'reviewPanel':复核,
                    '提问面':提问面,
                    '收件面':收件面,
                }
            return 上下文.slots.register({
                'name':槽名工具调用视图,
                'key':提问工具名,
                'inject':注入,
            },提问行)
        上下文.slots.inject(槽名工具调用视图,登记)

    ################################ 待办行 ################################

    @classmethod
    def 登记待办行(类,上下文:上下文):
        '登记待办历史索引与 todo_write 行'
        待办历史工具.登记待办历史(上下文)

        def 登记()->object:
            '按会话注入历史读取'

            def 注入(会话标识:object,*位置参数:object)->dict:
                '这一会话的待办历史与历史快照'
                绑定=类.要求绑定(上下文,会话标识)
                目标=上下文.uiConversation.binding(绑定).target(待办历史目标)
                return {'待办历史':目标,'会话':绑定.session}
            return 上下文.slots.register({
                'name':槽名工具调用视图,
                'key':待办工具名,
                'inject':注入,
            },待办行)
        上下文.slots.inject(槽名工具调用视图,登记)


default=工具界面插件
