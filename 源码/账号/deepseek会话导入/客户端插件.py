'把导入动作挂到 sidebar.session.action'
__all__=['deepseek会话导入界面插件']

class deepseek会话导入界面插件:
    '等侧栏声明会话动作槽之后挂上按钮'
    依赖=['slots','deepseekChatImport','workspaceRegistry','sessions']

    def __init__(自身,上下文,配置值=None):
        '记下上下文与原始配置'
        自身.上下文=上下文
        自身.配置值=配置值

    def 初始化(自身):
        上下文=自身.上下文
        def 注入(*位置参数):
            '对话框直接调用宿主服务和工作区注册表'
            return {
                '导入服务':上下文.deepseekChatImport,
                '工作区注册表':上下文.workspaceRegistry,
                '会话存储':上下文.sessions,
            }

        def 登记():
            '槽位声明之后才登记这一条动作'
            from .ui_导入会话 import 导入会话动作
            return 上下文.slots.register({
                'name':'sidebar.session.action',
                'id':'deepseek-chat-import',
                'inject':注入,
            },导入会话动作)

        上下文.slots.inject('sidebar.session.action',登记)

default=deepseek会话导入界面插件
