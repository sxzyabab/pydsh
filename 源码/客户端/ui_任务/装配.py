from __future__ import annotations
lazy from typing import TYPE_CHECKING as 仅类型检查
lazy from .任务列表界面 import 任务列表动作
if 仅类型检查:
    from ...依赖.cordis import 上下文

__all__=['任务界面插件','任务列表动作']


class 任务界面插件:
    '在会话头部挂上这一会话的后台任务'
    依赖=['jobController','slots']

    def __init__(自身,上下文:上下文,配置值:object=None):
        '记下上下文与原始配置'
        自身.上下文=上下文
        自身.配置值=配置值

    def 初始化(自身):
        上下文=自身.上下文

        def 登记动作()->object:
            '等头部动作槽出现再登记'
            def 注入面(*位置参数:object)->dict:
                '名册、观察和停止。名册状态是服务对象'
                名册=上下文.jobController.名册
                模型=名册.状态
                def 监视行(会话标识:object)->object:
                    '挂载期间保持这一会话的名册'
                    return 名册.监视表行(会话标识)
                def 观测(会话标识:object,标识:object)->object:
                    '开始观察一条作业的实时输出'
                    return 名册.观察(会话标识,标识)
                def 停止作业(会话标识:object,作业标识:object)->bool:
                    '登记表接纳这次停止则为真'
                    结果=名册.终止(会话标识,作业标识).等待()
                    return 结果['ok']
                return {
                    '作业':模型,
                    'watchRows':监视行,
                    'observe':观测,
                    'killJob':停止作业,
                }
            return 上下文.slots.register({
                'name':'conversation.session.header.actions',
                'id':'job-list',
                'order':20,
                'inject':注入面,
            },任务列表动作)
        上下文.slots.inject('conversation.session.header.actions',登记动作)

default=任务界面插件
