'登记腾讯文档托管 MCP，并在插件页显示账号'
from .文案 import 账号文案

__all__=['腾讯文档插件','账号文案']

服务器名='tencent-docs'
凭据键='mcp-client/tencent-docs'
引导=(
    '名为 `mcp__tencent-docs__*` 的工具来自腾讯文档插件。'
    '在面向用户的回复里，把它称作腾讯文档插件，不要称作 MCP。'
    '如果工具列表里没有 `mcp__tencent-docs__*` 工具，说明腾讯文档尚未连接；'
    '请让用户在插件中的腾讯文档插件页连接它。'
)
默认地址='https://docs.qq.com/openapi/mcp'

class 配置模式:
    '腾讯文档 MCP 端点与工具加载方式'
    def 校验数据(自身,数据=None):
        if 数据 is None:
            数据={}
        if not isinstance(数据,dict):
            raise TypeError('tencent-docs 配置必须是对象')
        地址=数据['url'] if 'url' in 数据 else 默认地址
        加载=数据['toolLoading'] if 'toolLoading' in 数据 else 'on-demand'
        if not isinstance(地址,str) or len(地址.strip())==0:
            raise ValueError('tencent-docs：url 不得为空')
        if 加载 not in ('eager','on-demand'):
            raise ValueError('tencent-docs：toolLoading 必须是 eager 或 on-demand')
        return {'url':地址,'toolLoading':加载}

配置=配置模式()

class 腾讯文档插件:
    '登记 MCP 服务器、系统提示引导，以及插件页账号'
    依赖=['mcpManager','systemPrompt']
    Config=配置

    def __init__(自身,上下文,配置值=None):
        '记下上下文与原始配置'
        自身.上下文=上下文
        自身.配置值=配置值

    def 初始化(自身):
        上下文=自身.上下文
        配置值=自身.配置值
        部署=配置.校验数据(配置值)
        上下文.mcpManager.登记(服务器名,{
            'transport':'streamable-http',
            'url':部署['url'],
            'oauth':{'credentialKey':凭据键},
            'toolLoading':部署['toolLoading'],
        })
        上下文.systemPrompt.段落({
            'name':服务器名,
            'order':上下文.systemPrompt.获取段落顺序('MCP_SERVERS'),
            'text':引导,
        })
        def 挂账号(作用域):
            def 装():
                return 作用域.mcpAccounts.登记({
                    'server':服务器名,
                    'packageName':'@deepseek-ai/dsh-tencent-docs',
                    'copy':账号文案,
                })
            作用域.副作用(装,'tencent-docs: Plugins page account')
        上下文.inject(['mcpAccounts'],挂账号)

default=腾讯文档插件
