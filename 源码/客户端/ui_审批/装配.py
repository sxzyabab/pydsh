'浏览器里的审批：固定快捷键，并消费作用域里的审批瀑布'
import threading
from .异常 import 审批委托#委托标记
from . import 审批面板
from . import 约定

__all__=['审批界面插件','审批面板','约定']


class 审批界面插件:
    '安装审批的固定快捷键，以及作用域里的审批瀑布'
    依赖=['sessions','uiSession','slots']#所需服务

    def __init__(自身,上下文,配置值=None):
        '记下上下文与原始配置'
        自身.上下文=上下文
        自身.配置值=配置值

    def 初始化(自身):
        上下文=自身.上下文

        def 装快捷键(范围):
            '快捷键服务起来之后，登记允许和拒绝的固定参考'
            def 允许标签():
                '快捷键上显示允许一次'
                return '允许一次'#中文表原文
            def 登记允许():
                '登记允许一次的固定快捷键'
                return 范围.shortcuts.registerFixed({
                    'id':'approval.allow',
                    'label':允许标签,
                    'keys':['Enter'],
                    'bindings':[{'code':'Enter','modifiers':[]}],#物理键，和显示键分开
                    'group':'approval',
                })
            范围.副作用(登记允许,'ui-approval: fixed allow reference')#登记的寿命跟这个副作用走
            def 拒绝标签():
                '快捷键上显示拒绝'
                return '拒绝'#中文表原文
            def 登记拒绝():
                '登记拒绝的固定快捷键'
                return 范围.shortcuts.registerFixed({
                    'id':'approval.reject',
                    'label':拒绝标签,
                    'keys':['Esc'],
                    'bindings':[{'code':'Escape','modifiers':[]}],#物理键是 Escape，显示写成 Esc
                    'group':'approval',
                })
            范围.副作用(登记拒绝,'ui-approval: fixed reject reference')
        上下文.依赖启动(['shortcuts'],装快捷键)

        def 优先级(_交互):
            '和其它待处理交互同一级'
            return 0
        登记待处理=上下文.uiSession.登记待处理交互(优先级)

        def 选择(属性):
            '只选中待决审批'
            待=属性.get('pendingInteraction')
            if isinstance(待,约定.槽.待决审批):
                return 待
            return None

        def 注入(*位置参数):
            '槽位可能传入会话键和动作'
            return {}

        def 登记撰写():
            '撰写链声明之后，把审批面板登记进去'
            return 上下文.slots.register({
                'name':'conversation.composer',
                'priority':1,#高于输入栏
                'select':选择,
                'inject':注入,
                'children':{
                    'conversation.approval.detail':{'kind':'single','scope':'session'},
                },
            },审批面板.审批面板)
        上下文.slots.inject('conversation.composer',登记撰写)

        def 监听(派发对象,拥有方,请求,下一):
            '有会话就挂上待决审批，作答、委托或取消后再把结果交回瀑布'
            会话标识=上下文.sessions.scopeOf(拥有方)
            if 会话标识 is None:
                return 下一()
            呈现={'toolName':请求['toolName']}
            if 'callId' in 请求 and 请求['callId'] is not None:
                呈现['callId']=请求['callId']
            if 'reason' in 请求 and 请求['reason'] is not None:
                呈现['reason']=请求['reason']
            if 'displayReason' in 请求 and 请求['displayReason'] is not None:
                呈现['displayReason']=请求['displayReason']
            if 'signal' in 请求 and 请求['signal'] is not None:
                呈现['signal']=请求['signal']
            待=约定.槽.待决审批(会话标识,呈现)
            完成=threading.Event()#域卸下要等本轮 finally
            def 委托清理():
                '域卸下时把未作答的请求交给下一环，并等本轮收尾'
                待.委托()
                完成.wait()
            撤销=登记待处理(待,委托清理)
            try:
                try:
                    return 待.结果
                except 审批委托 as 错误:
                    if 待.是委托(错误):
                        return 下一()
                    raise
            finally:
                撤销()
                完成.set()
        上下文.监听('approval/request',监听)

default=审批界面插件
