'CLI 应用插件的账号服务：登记第三方 CLI、串行跑账号操作、在插件页展示'
from ...依赖.cordis import 服务
from ...工具.超时 import 定时器延迟上限毫秒
from ...基础设施.通用工具 import 是否正安全整数
from .异常 import 命令行账号错误
from .执行器 import 命令执行器
from .上下文 import 登记路径上下文
from .运行时 import 账号运行时,失败细节
from . import 执行器,上下文,运行时

__all__=[
    '命令行账号插件','命令行账号服务','命令行账号错误',
    '失败细节','执行器','上下文','运行时',
]

默认超时=30000

class 配置模式:
    '所有已登记 CLI 共用的命令时限'
    def 校验数据(自身,数据=None):
        if 数据 is None:
            数据={}
        if not isinstance(数据,dict):
            raise TypeError('cli-account 配置必须是对象')
        超时=数据['commandTimeoutMs'] if 'commandTimeoutMs' in 数据 else 默认超时
        if isinstance(超时,bool) or not 是否正安全整数(超时) or 超时>定时器延迟上限毫秒:
            raise ValueError('cli-account：commandTimeoutMs 必须是不大于 '+str(定时器延迟上限毫秒)+' 的正整数')
        return {'commandTimeoutMs':int(超时)}

配置=配置模式()

class 命令行账号服务(服务):
    '持有各插件登记的 CLI 路径与账号操作'
    依赖=['subprocess','systemPrompt']
    Config=配置

    def __init__(自身,上下文,配置值=None):
        super().__init__(上下文,'cliAccounts')
        自身.配置=配置.校验数据(配置值)
        自身._拥有者=上下文

    def 登记(自身,登记项):
        """登记一个插件的 CLI 与账号。
        文案已是中文常量，不再走多语言字典"""
        调用方=自身._拥有者
        名=登记项['name']
        包名=登记项['packageName']
        cli=登记项['cli']
        执行=命令执行器(cli['program'],cli['executable'],自身.配置['commandTimeoutMs'])
        运行=账号运行时({
            'name':名,
            'account':登记项['account'],
            'check':登记项['check'],
            'cancellable':登记项.get('cancellable') or [],
            'authorizationHosts':登记项.get('authorizationHosts') or [],
            'perform':登记项['perform'],
            'executor':执行,
            'logger':getattr(调用方,'logger',None) or getattr(调用方,'日志',None),
        })
        操作表=登记项['operations']
        文案=登记项['copy']
        def 展示(视图):
            显示=登记项['present'](视图)
            失败=None if 视图.get('result') is None else 视图['result'].get('failure')
            if 显示.get('failure') is None or 失败 is None:
                return 显示
            详情=失败细节(失败)
            失败块=dict(显示['failure'])
            失败块['details']=详情
            结果=dict(显示)
            结果['failure']=失败块
            return 结果
        状态={'句柄':None}
        def 装():
            拆路径=登记路径上下文(调用方,名+':cli',cli)
            def 拆运行():
                运行.dispose()
            def 挂页(作用域):
                def 装页():
                    return 作用域.connectorAccounts.登记({
                        'key':包名,
                        'packageName':包名,
                        'source':{
                            'snapshot':运行.snapshot,
                            'observe':运行.observe,
                            'refresh':运行.refresh,
                            'start':运行.start,
                            'cancel':运行.cancel,
                        },
                        'operations':操作表,
                        'copy':文案,
                        'present':展示,
                    })
                作用域.副作用(装页,名+': Plugins page account')
            页=调用方.inject(['connectorAccounts'],挂页)
            def 拆():
                if hasattr(页,'dispose'):
                    页.dispose()
                elif callable(页):
                    页()
                拆运行()
                拆路径()
            return 拆
        拆除=调用方.副作用(装,'cliAccounts.register('+名+')')
        def 句柄拆除():
            拆除()
        状态['句柄']={
            'snapshot':运行.snapshot,
            'publish':运行.发布,
            'refresh':运行.refresh,
            'dispose':句柄拆除,
        }
        return 状态['句柄']

class 命令行账号插件:
    '挂上命令行账号服务'
    依赖=['subprocess','systemPrompt']
    Config=配置

    def __init__(自身,上下文,配置值=None):
        '记下上下文与原始配置'
        自身.上下文=上下文
        自身.配置值=配置值

    def 初始化(自身):
        命令行账号服务(自身.上下文,自身.配置值)

default=命令行账号插件