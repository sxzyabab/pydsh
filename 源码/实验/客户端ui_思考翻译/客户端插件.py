'可选 Remote 与思考槽的登记'
from dataclasses import dataclass as 数据类,field as 字段
from ..机器翻译 import 码元数#UTF-16 长度
from .偏好表单 import 翻译偏好表单,翻译偏好变了
from .思考正文 import 思考正文
from .思考设置 import 思考设置

__all__=['翻译偏好状态','翻译偏好存储','思考翻译界面插件']

组合包名='@deepseek-ai/dsh-experimental-cot-translation-bundle'#插件页键


@数据类
class 翻译偏好状态:
    '宿主已接受的偏好、请求上限与合格路由'
    偏好:dict=字段(default_factory=dict)
    上限:int=0
    可用:list=字段(default_factory=list)


class 翻译偏好存储:
    '已接受偏好、请求上限与合格路由的唯一主人。写入后广播 cot-translation/changed'
    def __init__(自身,上下文,快照):
        '初值来自宿主这一次的限额回答'
        自身.上下文=上下文
        自身.状态=翻译偏好状态(
            偏好=dict(快照['preferences']),
            上限=快照['maxTextChars'],
            可用=list(快照['availableProviders'] or []),
        )

    def 读偏好(自身):
        '已接受的提供方和语言'
        return 自身.状态.偏好

    def 读上限(自身):
        '单次请求的 UTF-16 上限'
        return 自身.状态.上限

    def 读可用(自身):
        '当前合格的提供方路由'
        return 自身.状态.可用

    def 收下(自身,结果):
        '把宿主最新一版限额整份写进状态'
        自身.状态.偏好=dict(结果['preferences'])
        自身.状态.上限=结果['maxTextChars']
        自身.状态.可用=list(结果['availableProviders'] or [])
        自身.上下文.广播(翻译偏好变了)


class 思考翻译界面插件:
    '挂会话绑定的翻译，并在生成的 Remote 之前卸掉界面'
    依赖=['cotTranslation','slots','configForms']

    def __init__(自身,上下文,配置值=None):
        '记下上下文与原始配置'
        自身.上下文=上下文
        自身.配置值=配置值

    def 初始化(自身):
        上下文=自身.上下文

        def 登记界面(子上下文,配置值=None):
            '偏好镜像和两个槽。初值读完才登记'
            #修订号用来丢掉读到一半又过期的限额
            修订=0
            上次读取修订=-1
            收下的修订=-1
            在途=False

            def 读取():
                '修订变了就再读，直到读到稳定的一版'
                nonlocal 上次读取修订
                while True:
                    观测=修订
                    上次读取修订=观测
                    结果=子上下文.cotTranslation.limits(None)
                    if 观测==修订:
                        return 结果#读的过程中没有再失效

            def 刷新():
                '把宿主偏好和请求上限写进快照'
                nonlocal 在途,收下的修订,上次读取修订
                if 在途 or 收下的修订<0:
                    return#已经在刷新，或还没有初值
                在途=True
                try:
                    try:
                        结果=读取()
                        if isinstance(结果,dict) and 'preferences' in 结果:
                            镜像.收下(结果)
                            收下的修订=上次读取修订
                    except Exception:
                        子上下文.日志.警告('cot-translation: could not refresh Host preferences and request limits')#刷新失败只记日志
                finally:
                    在途=False
                    if 修订!=上次读取修订:
                        刷新()#读的过程中又失效了

            def 失效(*位置参数):
                '宿主事实变了就再读限额'
                nonlocal 修订
                修订=修订+1
                刷新()

            #这些宿主事实一变，限额就失效
            拆除监听=[
                子上下文.监听('settings/document-updated',失效),
                子上下文.监听('llm/adapters-updated',失效),
                子上下文.监听('deepseek-account/session-expired',失效),
                子上下文.监听('deepseek-account/model-sign-in-required',失效),
                子上下文.监听('credentials/record-updated',失效),
                子上下文.监听('credentials/reference-updated',失效),
            ]

            def 登记监听():
                '卸界面时摘掉这些转发'
                def 拆():
                    '逐个退订'
                    for 退订函数 in 拆除监听:
                        if callable(退订函数):
                            退订函数()
                return 拆
            子上下文.副作用(登记监听)#随界面纤程
            #初值读不到就不挂界面，避免把读取失败变成插件失败
            初值=读取()
            if not isinstance(初值,dict) or 'preferences' not in 初值:
                子上下文.日志.警告('cot-translation: translation preferences are unavailable')
                return
            快照=初值
            镜像=翻译偏好存储(子上下文,快照)

            收下的修订=上次读取修订
            作用域=子上下文.configForms.get('cot-translation')

            def 订作用域():
                '草稿或已接受值变化时重新读宿主'
                return 子上下文.configForms.订变化(失效)#退订器
            子上下文.副作用(订作用域)
            #配置表单暂存提供方和语言
            表单=翻译偏好表单(作用域)

            def 拆表单():
                '卸界面时拆掉表单订阅'
                def 拆():
                    '释放已接受偏好'
                    表单.拆除()
                return 拆
            子上下文.副作用(拆表单)

            def 注入正文(会话标识,*位置参数):
                '这一会话的偏好、上限和翻译回调'
                def 翻译请求(请求):
                    '限额没对齐就先刷新，再按已接受的选择翻译'
                    if 收下的修订!=修订:
                        刷新()
                    当前偏好=镜像.读偏好()
                    语言不符=当前偏好['targetLanguage']!='auto' and 请求['targetLanguage']!=当前偏好['targetLanguage']
                    if (收下的修订!=修订 or 请求['provider']!=当前偏好['provider']
                            or 语言不符 or 码元数(请求['text'])>镜像.读上限()):
                        raise RuntimeError('翻译偏好或上限已改变')
                    带会话=dict(请求)
                    带会话['sessionId']=会话标识#这一展开区所属会话
                    return 子上下文.cotTranslation.translate(带会话)
                return {
                    '翻译偏好':镜像,
                    'translate':翻译请求,#一段一次
                }

            def 登记正文():
                '登记展开思考的正文槽'
                return 子上下文.slots.register({
                    'name':'conversation.chat.reasoning.body',
                    'inject':注入正文,
                },思考正文)
            子上下文.slots.inject('conversation.chat.reasoning.body',登记正文)#声明出现时登记

            def 注入设置():
                '表单动作、偏好对象与合格路由刷新'
                面=表单.注入()
                交出=dict(面)#复制份额
                交出['翻译偏好']=镜像#合格路由跟着偏好一起变
                交出['refreshProviders']=失效#不发送思考
                return 交出

            def 登记设置():
                '登记这个组合包的插件配置'
                return 子上下文.slots.register({
                    'name':'plugins.bundle.config',
                    'key':组合包名,
                    'inject':注入设置,
                },思考设置)
            子上下文.slots.inject('plugins.bundle.config',登记设置)#声明出现时登记

        登记界面(上下文)#服务已经在这一棵树上

default=思考翻译界面插件
