from .异常 import 模型设置错误
from ...配置.配置 import 设置冲突错误
from .上手引导配置 import 配置
from . import (
    DeepSeek模型编辑器,
    上手引导配置,
    密钥判定,
    密钥输入,
    存储,
    协议标注,
    异常,
    引导对话框,
    引导模态,
    模型分区交互,
    模型分区渲染,
    模型分区页面,
    模型列表编辑器组件,
    模型列表编辑器渲染,
    模型推理强度,
    模型表行,
    模型设置规格,
    模型输入类型,
    槽位约定,
    编辑器页脚,
    自定义提供方卡片,
    欢迎存储,
    欢迎通知,
    提供方编辑器交互,
    提供方编辑器渲染,
    提供方编辑器组件,
    样式_欢迎通知,
    样式_引导模态,
    样式_官方引导,
    样式_模型分区,
)
from .存储 import 模型设置存储,设置模式,操作集
from .欢迎存储 import 欢迎通知设置命名空间,欢迎通知存储

#旧模块名继续指向拆分后的组件模块
模型分区=模型分区页面
模型列表编辑器=模型列表编辑器组件
提供方编辑器=提供方编辑器组件

__all__=[
    'DeepSeek模型编辑器','密钥判定','密钥输入','存储','协议标注',
    '模型分区','模型列表编辑器','模型推理强度','模型表行','模型输入类型',
    '槽位约定','编辑器页脚','自定义提供方卡片','欢迎存储','欢迎通知',
    '引导对话框','引导模态','提供方编辑器',
    '模型设置界面插件','配置','异常','上手引导配置',
    '登记界面','已加载则刷新',
]

def 已加载则刷新(控制器):
    '没打开过的模型页不因后台失效去拉取'
    if 控制器.存储.读快照().状态=='idle':
        return
    控制器.加载()

def 登记界面(上下文,配置值=None):
    '登记模型页、预览说明和官方 DeepSeek 引导，并在推送失效时刷新已打开的页。引导开关用插件配置'
    已配=配置({} if 配置值 is None else 配置值)
    预览说明已登记=[False]#桌面归属是部署常量：第一页定性，之后到达的页面不再登记
    桌面壳=[None]#部署是不是桌面壳。第一页到达时定性

    def 挂上页面(页面):
        '挂载后才知道是不是桌面壳。槽登记是进程级的，只在这里补一次'
        if 页面 is None:
            raise 模型设置错误('调用方没有传入页面')
        if 桌面壳[0] is None:
            桌面壳[0]=getattr(页面.窗口,'dshDesktop',None) is not None
        if 预览说明已登记[0]:
            return
        预览说明已登记[0]=True
        if 桌面壳[0] is True:
            return#桌面壳自己负责引导，不登记预览说明
        上下文.slots.inject('settings.onboarding',登记欢迎)
    from ..ui_渲染器 import 挂接上页面
    挂接上页面(上下文,挂上页面,'ui-settings-models: 页面钩子')
    模式服务=上下文.settingsSchema
    模式=设置模式(
        再水合=模式服务.再水合,
        校验=模式服务.校验,
        路径节点=模式服务.路径节点,
        取路径=模式服务.取路径,
        有路径=模式服务.有路径,
        设路径=模式服务.设路径,
        删路径=模式服务.删路径,
    )
    def 存凭据(引用,值):
        '存一条凭据。拒绝时返回宿主消息'
        try:
            上下文.credentialsController.set(引用,值)
        except Exception as 错误:
            return str(错误)
        return None
    def 卸凭据(引用):
        '去掉一条凭据。拒绝时返回宿主消息'
        try:
            上下文.credentialsController.unset(引用)
        except Exception as 错误:
            return str(错误)
        return None
    def 写设置(名字空间,操作表,期望修订):
        '按路径改一个设置命名空间。写后重读该节，宿主拒绝时按冲突与拒绝两路交给界面'
        try:
            设置=上下文.获取服务('settings',False)
            if 设置 is None:
                return {'kind':'refused','message':'设置还没上线：持久化写回未实现'}
            设置.mutate(名字空间,操作表,期望修订)
        except Exception as 错误:
            if isinstance(错误,设置冲突错误):
                return {'kind':'conflict','message':str(错误)}
            return {'kind':'refused','message':str(错误)}
        for 行 in 设置.describe({'redactSecrets':True}):
            if 行['ns']==名字空间:
                return {'kind':'written','view':行}
        return {'kind':'refused','message':'设置命名空间 "'+名字空间+'" 在写入后不见了'}
    def 探询模型(设置名,请求):
        '问端点现在有哪些模型'
        try:
            模型=上下文.llm.发现模型(设置名,请求)
        except Exception as 错误:
            return {'kind':'refused','message':str(错误)}
        return {'kind':'found','models':模型}
    操作=操作集(
        存凭据=存凭据,
        卸凭据=卸凭据,
        写设置=写设置,
        探询模型=探询模型,
    )
    控制器=模型设置存储(上下文,模式)
    #模型页、预览说明、官方引导各登记一个槽。失效只刷新已经打开过的页
    def 注入模型(*位置参数):
        '模型页的存储、操作与模式'
        return {
            '控制器':控制器,
            'operations':操作,
            'schema':模式,
        }
    def 注入官方(*位置参数):
        '官方引导复用同一份存储'
        return {
            'automatic':已配['credentialOnboarding'] is True and 桌面壳[0] is not True,
            '控制器':控制器,
            'operations':操作,
            'schema':模式,
        }
    欢迎控制器=欢迎通知存储(上下文,上下文.configForms.get(欢迎通知设置命名空间))
    def 注入欢迎(*位置参数):
        '预览说明的确认存储'
        return {
            '控制器':欢迎控制器,
        }
    def 推送失效():
        '设置、凭据、适配器或连接重置时，已打开的模型页再读一次'
        def 刷新模型(*_位置):
            '忽略事件参数'
            已加载则刷新(控制器)
        拆除器=[
            上下文.监听('settings/document-updated',刷新模型),
            上下文.监听('credentials/record-updated',刷新模型),
            上下文.监听('credentials/reference-updated',刷新模型),
            上下文.监听('llm/adapters-updated',刷新模型),
        ]
        def 拆除():
            '停欢迎跟随，并拆掉这些监听'
            欢迎控制器.拆除()
            for 拆 in 拆除器:
                拆()
        return 拆除
    上下文.副作用(推送失效,'ui-settings-models: pushed invalidations')
    def 导航():
        '侧栏标题'
        return '模型'
    def 登记模型():
        '登记 settings.section 的模型页，并留出卡片和页脚空位'
        return 上下文.slots.register({
            'name':'settings.section',
            'id':'models',
            'order':10,
            'label':导航,
            'inject':注入模型,
            'children':{
                'settings.models.provider-card':{'kind':'keyed','scope':'root'},
                'settings.models.footer':{'kind':'list','scope':'root'},
            },
        },模型分区.模型分区)
    上下文.slots.inject('settings.section',登记模型)
    def 登记欢迎():
        '浏览器里才登记预览说明'
        return 上下文.slots.register({
            'name':'settings.onboarding',
            'id':'welcome-notice',
            'order':-100,
            'inject':注入欢迎,
        },欢迎通知.欢迎通知)
    def 登记官方():
        '官方 DeepSeek 引导，并留出登录空位'
        return 上下文.slots.register({
            'name':'settings.onboarding',
            'id':'deepseek-official',
            'order':0,
            'inject':注入官方,
            'children':{
                'settings.models.sign-in':{'kind':'single','scope':'root'},
            },
        },引导对话框.官方引导对话框)
    上下文.slots.inject('settings.onboarding',登记官方)


class 模型设置界面插件:
    '登记模型界面。引导选项随插件配置交给界面，不往旧页面写脚本'
    依赖=[
        'slots','credentials','llm','agentDefaultModel',
        'configForms','settingsSchema',
    ]#settings 是可选的：设置服务缺席时这一页照常登记，只标不可用
    可选依赖=['settings']#设置缺席时模型目录照常读，配置一律只读
    Config=配置

    def __init__(自身,上下文,配置值=None):
        '记下上下文与原始配置'
        自身.上下文=上下文
        自身.配置值=配置值

    def 初始化(自身):
        上下文=自身.上下文
        配置值=自身.配置值
        登记界面(上下文,配置值)

default=模型设置界面插件
