'登记企业微信 CLI 账号与上游入口技能'
from .目录 import 程序名,解析可执行
from .账号 import 绑定执行
from .展示 import 企业微信包名,操作表,区块文案,展示账号
from .技能 import 入口路径,企业微信技能集
from . import 目录,账号,展示,技能,技能

__all__=['企业微信插件','目录','账号','展示','技能']

class 配置模式:
    'wecom-cli 与上游指南目录'
    def 校验数据(自身,数据=None):
        if 数据 is None:
            数据={}
        if not isinstance(数据,dict):
            raise TypeError('wecom 配置必须是对象')
        目录值=数据.get('binDir')
        技能目录=数据.get('skillsDir')
        if 目录值 is not None and (not isinstance(目录值,str) or len(目录值.strip())==0):
            raise ValueError('wecom：binDir 不得为空')
        if 技能目录 is not None and (not isinstance(技能目录,str) or len(技能目录.strip())==0):
            raise ValueError('wecom：skillsDir 不得为空')
        return {'binDir':目录值,'skillsDir':技能目录}

配置=配置模式()

class 企业微信插件:
    '登记入口技能与 CLI 授权'
    依赖=['cliAccounts','upstreamSkills']
    Config=配置

    def __init__(自身,上下文,配置值=None):
        '记下上下文与原始配置'
        自身.上下文=上下文
        自身.配置值=配置值

    def 初始化(自身):
        '登记上游指南和 CLI 账号，技能状态变化时再发布'
        上下文=自身.上下文
        配置值=自身.配置值
        部署=配置.校验数据(配置值)
        可执行路径=解析可执行(部署.get('binDir'))
        指南=上下文.upstreamSkills.登记({
            'name':'wecom','entry':入口路径,'set':企业微信技能集,'skillsDir':部署.get('skillsDir'),
        })
        取状态=指南['state'] if callable(指南.get('state')) else (lambda:指南['state'])
        句柄=上下文.cliAccounts.登记({
            'name':'wecom',
            'packageName':企业微信包名,
            'cli':{'product':'WeCom','program':程序名,'executable':可执行路径,'scripts':True},
            'account':{'state':'unchecked','skills':取状态()},
            'check':'check',
            'cancellable':['authorizing'],
            'authorizationHosts':['work.weixin.qq.com'],
            'perform':绑定执行(指南),
            'operations':操作表,
            'copy':区块文案,
            'present':展示账号,
        })
        def 装():
            def 同步(状态):
                账号=dict(句柄['snapshot']()['account'])
                账号['skills']=状态
                句柄['publish'](账号)
            return 指南['watch'](同步)
        上下文.副作用(装,'wecom: guides')

default=企业微信插件
