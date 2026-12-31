'可选 Remote 与思考槽的登记'
lazy from dataclasses import dataclass as 数据类#冻结值对象装饰器
lazy from ..机器翻译 import 翻译工具#UTF-16 码元长度
lazy from .偏好 import 翻译偏好#宿主与草稿共用的偏好值对象
lazy from .偏好表单 import 翻译偏好表单,翻译偏好变了#设置表单与偏好变化事件名
lazy from .思考正文 import 思考正文#展开思考的正文组件
lazy from .思考设置 import 思考设置#插件页设置组件

__all__=['翻译偏好状态','翻译偏好存储','思考翻译界面插件']
组合包名='@deepseek-ai/dsh-experimental-cot-translation-bundle'#插件页键


@数据类(frozen=True)
class 翻译偏好状态:
    '宿主已接受的偏好、请求上限与合格路由'
    偏好:翻译偏好
    上限:int
    可用:tuple

    @classmethod
    def 从宿主快照(类,快照):
        '宿主 limits 回答入站时校验并包装一次'
        if not isinstance(快照,dict):
            raise ValueError('翻译限额快照必须是对象')
        if 'preferences' not in 快照:
            raise ValueError('翻译限额快照缺少 preferences')
        if 'maxTextChars' not in 快照:
            raise ValueError('翻译限额快照缺少 maxTextChars')
        if 'availableProviders' not in 快照:
            raise ValueError('翻译限额快照缺少 availableProviders')
        偏好=翻译偏好.解析(快照['preferences'])
        上限=快照['maxTextChars']
        if isinstance(上限,bool) or not isinstance(上限,int):
            raise ValueError('翻译文本上限必须是整数')
        可用原值=快照['availableProviders']
        if 可用原值 is None:
            可用=()#null 视为空路由
        else:
            可用=tuple(可用原值)
        for 提供方 in 可用:
            if not isinstance(提供方,str):
                raise ValueError('可用翻译提供方必须是字符串列表')
        return 类(偏好=偏好,上限=上限,可用=可用)

    def 允许请求(自身,请求):
        '已接受偏好和上限同时接受这一段请求文本'
        return 自身.偏好.匹配请求(请求) and 翻译工具.码元数(请求.文本)<=自身.上限


class 翻译偏好存储:
    '已接受偏好、请求上限与合格路由的唯一主人。写入后广播 cot-translation/changed'
    def __init__(自身,上下文,快照):
        '初值来自宿主这一次的限额回答'
        自身.上下文=上下文
        自身.状态=翻译偏好状态.从宿主快照(快照)

    def 读偏好(自身):
        '已接受的提供方和语言'
        return 自身.状态.偏好

    def 读上限(自身):
        '单次请求的 UTF-16 上限'
        return 自身.状态.上限

    def 读可用(自身):
        '当前合格的提供方路由'
        return 自身.状态.可用

    def 读状态(自身):
        '偏好、上限与合格路由的整份冻结快照'
        return 自身.状态

    def 收下(自身,快照):
        '把宿主最新一版限额整份写进状态'
        自身.状态=翻译偏好状态.从宿主快照(快照)
        自身.上下文.广播(翻译偏好变了)


class 思考翻译界面插件:
    '挂会话绑定的翻译，并在生成的 Remote 之前卸掉界面'
    依赖=['cotTranslation','slots','configForms']

    def __init__(自身,上下文,配置值=None):
        '记下上下文与原始配置'
        自身.上下文=上下文
        自身.配置值=配置值

    def 初始化(自身):
        '登记限额镜像、正文槽与设置槽'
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
                        镜像.收下(结果)
                        收下的修订=上次读取修订
                    except Exception:
                        子上下文.日志.警告('思考翻译：无法刷新宿主偏好与请求上限')#刷新失败只记日志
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
            拆除监听=(子上下文.监听('settings/document-updated',失效),
                子上下文.监听('llm/adapters-updated',失效),
                子上下文.监听('deepseek-account/session-expired',失效),
                子上下文.监听('deepseek-account/model-sign-in-required',失效),
                子上下文.监听('credentials/record-updated',失效),
                子上下文.监听('credentials/reference-updated',失效))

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
                子上下文.日志.警告('思考翻译：翻译偏好不可用')
                return
            镜像=翻译偏好存储(子上下文,初值)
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
                return 表单.拆除#退订器
            子上下文.副作用(拆表单)

            def 注入正文(会话标识,*位置参数):
                '这一会话的偏好、上限和翻译回调'
                def 发起翻译(请求):
                    '限额没对齐就先刷新，再按已接受的选择翻译'
                    if 收下的修订!=修订:
                        刷新()
                    当前状态=镜像.读状态()
                    if 收下的修订!=修订 or not 当前状态.允许请求(请求):
                        raise RuntimeError('翻译偏好或上限已改变')
                    带会话请求=请求.带会话(会话标识).转字典()#这一展开区所属会话
                    return 子上下文.cotTranslation.translate(带会话请求)
                return {'翻译偏好':镜像,'translate':发起翻译}#份额键是注入协议，保持英文

            def 登记正文():
                '登记展开思考的正文槽'
                return 子上下文.slots.register({'name':'conversation.chat.reasoning.body',
                    'inject':注入正文},思考正文)
            子上下文.slots.inject('conversation.chat.reasoning.body',登记正文)#声明出现时登记

            def 注入设置():
                '表单动作、偏好对象与合格路由刷新'
                交出=表单.注入()#注入协议字典，键名保持英文
                交出['翻译偏好']=镜像#合格路由跟着偏好一起变
                交出['refreshProviders']=失效#不发送思考
                return 交出

            def 登记设置():
                '登记这个组合包的插件配置'
                return 子上下文.slots.register({'name':'plugins.bundle.config',
                    'key':组合包名,'inject':注入设置},思考设置)
            子上下文.slots.inject('plugins.bundle.config',登记设置)#声明出现时登记

        登记界面(上下文)#服务已经在这一棵树上


default=思考翻译界面插件#加载器只读 default
