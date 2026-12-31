'登记与目标无关的会话装配、外壳、输入和停靠'
from __future__ import annotations
lazy from typing import TYPE_CHECKING as 仅类型检查
lazy from .提交设置 import 会话设置命名空间
lazy from .异常 import 对话错误
lazy from .服务 import 会话控制器
lazy from .输入.枢纽 import 输入枢纽
lazy from .输入.提交策略 import 提交策略
lazy from .输入.阻断 import 撰写器阻断登记表
lazy from .会话.装配 import 界面会话
lazy from .用户文本.用户文本 import 用户文本,纯文本,会话引用
lazy from .用户文本.会话引用规则 import 会话引用规则
lazy from .用户文本.空白字符规则 import 合并空白规则,修剪空白规则
lazy from .撰写器.队列条目 import 队列停靠条目
lazy from .撰写器.回车行为行 import 回车行为行
lazy from .撰写器.待办面板 import 待办停靠条目
lazy from .装配状态 import 装配状态
lazy from .槽登记 import 槽登记面
lazy from .快捷键装配 import 快捷键面
if 仅类型检查:
    from ...依赖.cordis import 上下文

__all__=['配置','对话界面插件']


class 对话配置工具:
    '插件配置的校验与收窄'

    @staticmethod
    def 解析(原始:object=None)->dict:
        '并发文件上传数，缺省 2，至少 1'
        值=2
        if isinstance(原始,dict) and 原始.get('maxConcurrentFileUploads') is not None:
            值=原始['maxConcurrentFileUploads']
        if not isinstance(值,int) or isinstance(值,bool) or 值<1:
            raise 对话错误('ui-conversation: maxConcurrentFileUploads must be a natural number')
        return {'maxConcurrentFileUploads':值}


class 对话界面插件(装配状态, 槽登记面, 快捷键面):
    '挂上会话核心和与目标无关的呈现'
    依赖=[
        'slots','sessions','fileUpload','uiSession','uiWorkspace','configForms',
    ]

    def __init__(自身,上下文:上下文,配置值:object=None):
        '记下上下文与原始配置'
        自身.上下文=上下文
        自身.配置值=配置值

    def 初始化(自身):
        #插件加载时收齐配置、会话面和槽
        上下文=自身.上下文
        配置值=自身.配置值
        if 配置值 is None:
            配置值=对话配置工具.解析({})
        elif not isinstance(配置值,dict) or 'maxConcurrentFileUploads' not in 配置值:
            配置值=对话配置工具.解析(配置值)
        并发=配置值['maxConcurrentFileUploads']
        会话面=上下文.sessions
        槽=上下文.slots
        工作区导航=上下文.uiWorkspace#工作区导航已在依赖里声明
        界面=界面会话(上下文,会话面)
        枢纽=输入枢纽(上下文)
        阻断表=撰写器阻断登记表(上下文)
        提交=提交策略(上下文,上下文.configForms.get(会话设置命名空间))
        自身.初始化状态(上下文,界面,会话面,槽,工作区导航,枢纽,阻断表,提交)

        #用户文本规则登记完再挂上文本槽
        界面.userText.register(会话引用规则)
        界面.userText.register(合并空白规则)
        界面.userText.register(修剪空白规则)
        def 用户文本注入(*位置参数:object)->dict:
            '规则修订和求值器。修订落在注册表上，变化用定义表广播'
            def 上报(错误:object):
                '变换失败记到日志，原文仍整段保留'
                上下文.日志.警告('ui-conversation: 用户文本变换失败',错误)
            return {
                '用户文本规则':界面.userText,
                'reportTransformFailure':上报,
            }
        槽.registerFactory({
            'name':'conversation.user.text',
            'scope':'session',
            'children':{
                'conversation.user.text.node':{'kind':'keyed','scope':'session','inline':True},
            },
            'inject':用户文本注入,
        },用户文本)
        def 登记文本节点():
            '纯文本和会话引用两个键'
            yield 槽.register({'name':'conversation.user.text.node','key':'text','priority':100},纯文本)
            yield 槽.register({'name':'conversation.user.text.node','key':'session','priority':100},会话引用)
        槽.inject('conversation.user.text.node',登记文本节点)

        #回车偏好订上设置，再挂进行为行
        def 拆提交():
            '释放偏好订阅'
            def 拆():
                '拆掉设置订阅'
                提交.释放()
            return 拆
        上下文.effect(拆提交)
        def 回车注入(*位置参数:object)->dict:
            '忙碌回车偏好和写入'
            return {
                '提交':提交,
            }
        def 登记回车行()->object:
            '通用设置里的忙碌回车行'
            return 槽.register({
                'name':'settings.general.item',
                'id':'composer-enter',
                'order':20,
                'inject':回车注入,
            },回车行为行)
        槽.inject('settings.general.item',登记回车行)

        上下文.effect(自身.订视图,'ui-conversation: View selection')
        #快捷键和文件动作在对应服务注入后登记
        上下文.inject(['shortcuts'],自身.装快捷键)
        上下文.inject(['commandUi'],自身.登记文件动作)

        #主槽与控制器在子槽登记完后挂上
        槽.inject('main',自身.挂主)
        上下文.plugin(会话控制器,{
            'input':枢纽,
            'blocks':阻断表,
            'maxConcurrentFileUploads':并发,
        })
        上下文.plugin(待办停靠条目)
        上下文.plugin(队列停靠条目)

配置=对话配置工具.解析
default=对话界面插件
