'登记钉钉 dws 账号，并挂打包入口技能根'
import os
from ...工具.超时 import 定时器延迟上限毫秒
from ...基础设施.通用工具 import 是否正安全整数
from ...技能 import 技能_文件系统
from .发行 import 程序名,可执行文件名,dws发行
from .账号 import 绑定执行
from .展示 import 钉钉包名,操作表,区块文案,展示账号
from . import 发行,账号,展示,技能

__all__=['钉钉插件','发行','账号','展示']

默认发布地址=[
    'https://github.com/DingTalk-Real-AI/dingtalk-workspace-cli/releases/download',
    'https://gitee.com/dingtalk-real-ai/dingtalk-workspace-cli/releases/download',
]
默认超时=300000

class 配置模式:
    'dws 与技能目录，以及下载前缀'
    def 校验数据(自身,数据=None):
        if 数据 is None:
            数据={}
        if not isinstance(数据,dict):
            raise TypeError('dingtalk 配置必须是对象')
        目录=数据.get('binDir')
        技能目录=数据.get('skillsDir')
        地址=数据['releaseUrls'] if 'releaseUrls' in 数据 else list(默认发布地址)
        超时=数据['releaseTimeoutMs'] if 'releaseTimeoutMs' in 数据 else 默认超时
        if 目录 is not None and (not isinstance(目录,str) or len(目录.strip())==0):
            raise ValueError('dingtalk：binDir 不得为空')
        if 技能目录 is not None and (not isinstance(技能目录,str) or len(技能目录.strip())==0):
            raise ValueError('dingtalk：skillsDir 不得为空')
        if not isinstance(地址,list) or len(地址)==0:
            raise ValueError('dingtalk：releaseUrls 必须至少列出一个 URL')
        for 项 in 地址:
            if not isinstance(项,str) or not 项.startswith('https://') or any(c in 项 for c in ' ?#@'):
                raise ValueError('releaseUrls: '+str(项)+' is not a URL')
        if isinstance(超时,bool) or not 是否正安全整数(超时) or 超时>定时器延迟上限毫秒:
            raise ValueError('dingtalk：releaseTimeoutMs 必须是正整数')
        return {'binDir':目录,'skillsDir':技能目录,'releaseUrls':list(地址),'releaseTimeoutMs':int(超时)}

配置=配置模式()

class 钉钉插件:
    '登记 dws 账号与文件系统技能根，并触发准备'
    依赖=['cliAccounts','skills']
    Config=配置

    def __init__(自身,上下文,配置值=None):
        '记下上下文与原始配置'
        自身.上下文=上下文
        自身.配置值=配置值

    def 初始化(自身):
        '配置校验后登记 dws 账号，并挂上技能根'
        #发行目录由 binDir、技能目录和下载前缀决定
        上下文=自身.上下文
        配置值=自身.配置值
        部署=配置.校验数据(配置值)
        配置档=上下文.get('profileContext') if hasattr(上下文,'get') else None
        日志=getattr(上下文,'logger',None) or getattr(上下文,'日志',None)
        发行实例=dws发行({
            'binDir':部署.get('binDir'),
            'skillsDir':部署.get('skillsDir'),
            'releaseUrls':部署['releaseUrls'],
            'releaseTimeoutMs':部署['releaseTimeoutMs'],
            'profile':配置档,
        },日志)
        #CLI 账号绑到这次发行的可执行文件
        可执行=os.path.join(发行实例.目录,可执行文件名())
        句柄=上下文.cliAccounts.登记({
            'name':'dingtalk',
            'packageName':钉钉包名,
            'cli':{
                'product':'DingTalk','program':程序名,'executable':可执行,
                'scripts':True,'ready':发行实例.installed,
            },
            'account':{'state':'unchecked'},
            'check':'check',
            'cancellable':['downloading','authorizing'],
            'authorizationHosts':['login.dingtalk.com'],
            'perform':绑定执行(发行实例),
            'operations':操作表,
            'copy':区块文案,
            'present':展示账号,
        })
        #技能根挂上后立刻刷新账号，并删掉被替换的旧文件
        上下文.plugin(技能_文件系统,{
            'providerName':'dingtalk',
            'includeDefaultRoots':False,
            'watch':True,
            'bundledSkillDir':发行实例.技能根,
        })
        句柄['refresh']()
        发行实例.prune()

default=钉钉插件
