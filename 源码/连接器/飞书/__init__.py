'登记飞书 CLI 账号与打包入口技能'
from .可执行 import 程序名,解析可执行
from .账号 import 执行操作
from .展示 import 飞书包名,操作表,区块文案,展示账号
from .技能 import 飞书技能提供方,入口路径
from . import 可执行,账号,展示,技能,技能

__all__=['飞书插件','可执行','账号','展示','技能']

class 配置模式:
    'lark-cli 所在目录'
    def 校验数据(自身,数据=None):
        if 数据 is None:
            数据={}
        if not isinstance(数据,dict):
            raise TypeError('feishu 配置必须是对象')
        目录=数据.get('binDir')
        if 目录 is not None and (not isinstance(目录,str) or len(目录.strip())==0):
            raise ValueError('feishu：binDir 不得为空')
        return {'binDir':目录}

配置=配置模式()

class 飞书插件:
    '登记 CLI 账号与入口技能'
    依赖=['cliAccounts','skills']
    Config=配置

    def __init__(自身,上下文,配置值=None):
        '记下上下文与原始配置'
        自身.上下文=上下文
        自身.配置值=配置值

    def 初始化(自身):
        上下文=自身.上下文
        配置值=自身.配置值
        部署=配置.校验数据(配置值)
        可执行路径=解析可执行(部署.get('binDir'))
        上下文.cliAccounts.登记({
            'name':'feishu',
            'packageName':飞书包名,
            'cli':{'product':'Feishu','program':程序名,'executable':可执行路径},
            'account':{'state':'unchecked'},
            'check':'check',
            'cancellable':['configuring','authorizing'],
            'authorizationHosts':['feishu.cn','larksuite.com'],
            'perform':执行操作,
            'operations':操作表,
            'copy':区块文案,
            'present':展示账号,
        })
        上下文.skills.登记提供方(lambda 控制:飞书技能提供方(入口路径))

default=飞书插件
