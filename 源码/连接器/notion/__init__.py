'登记 Notion 托管 MCP，并在插件页显示账号'
from __future__ import annotations
lazy from typing import TYPE_CHECKING as 仅类型检查,Literal
lazy from pydantic import BaseModel,ConfigDict,Field
if 仅类型检查:
    from ...依赖.cordis import 上下文

__all__=['notion插件']

服务器名='notion'
凭据键='mcp-client/notion'
引导=(
    '名为 `mcp__notion__*` 的工具来自 Notion 插件。'
    '在面向用户的回复里，把它称作 Notion 插件，不要称作 MCP。'
    '如果工具列表里没有 `mcp__notion__*` 工具，说明 Notion 尚未连接；'
    '请让用户在插件中的 Notion 插件页连接它。'
)
默认地址='https://mcp.notion.com/mcp'
操作表=(
    {'kind':'connect','notice':'Notion 已连接'},
    {'kind':'sign-out','notice':'已退出 Notion 登录'},
    {'kind':'retry'},
)


class Notion配置(BaseModel):
    'Notion MCP 端点与工具加载方式。缺席的键取默认值，未知键拒绝'
    model_config=ConfigDict(extra='forbid',populate_by_name=True,frozen=True)
    地址:str=Field(默认地址,alias='url',min_length=1,description='Notion MCP 端点')
    加载:Literal['eager','on-demand']=Field('on-demand',alias='toolLoading',description='eager 或 on-demand')


def 展示账号(视图:dict)->dict:
    '按 Notion 连接状态给出插件页区块，句子就地写'
    服务器=视图['account']
    if 服务器 is None:
        return {'phase':'checking','status':'正在检查连接','buttons':[],'notes':[]}
    授权=服务器['authorization'] if 'authorization' in 服务器 else None
    阶段=None if 授权 is None else 授权['phase']
    if 阶段=='waiting-browser':
        return {
            'phase':'connecting','status':'等待你在浏览器中确认','badge':'连接中',
            'detail':'已打开 Notion 授权页面。在 Notion 中确认后，回到这里查看结果。',
            'buttons':[
                {'label':'打开授权页面','command':{'kind':'open'},'variant':'primary'},
                {'label':'取消','command':{'kind':'cancel'},'variant':'ghost'},
            ],
            'notes':[],
        }
    if 阶段 in ('starting','exchanging','committing'):
        return {
            'phase':'connecting','status':'正在连接','badge':'连接中',
            'detail':'正在与 Notion 完成授权。',
            'buttons':[{'label':'取消','command':{'kind':'cancel'},'variant':'ghost'}],
            'notes':[],
        }
    失败={}
    if 阶段=='failed':
        失败={'failure':{'text':'授权未完成，请重试'}}
    状态=服务器['status']
    状态名=状态['state']
    if 状态名=='connected':
        return {
            'phase':'connected','status':'已连接','badge':'已连接',
            'detail':'可以在对话中直接请 Agent 使用 Notion。',
            'notes':[],
            'buttons':[
                {'label':'重新授权','command':{'kind':'start','operation':'connect'}},
                {
                    'label':'退出登录',
                    'command':{'kind':'start','operation':'sign-out'},
                    'confirm':{
                        'title':'退出 Notion 登录？',
                        'body':'将删除 DSH 保存的 Notion 授权，之后对话中无法使用 Notion。如需在 Notion 一侧撤销连接，请到 Notion 的设置中处理。',
                        'label':'退出登录',
                    },
                },
            ],
        }
    if 状态名 in ('connecting','reconnecting'):
        return {
            'phase':'connecting','status':'正在连接','badge':'连接中',
            'detail':'正在连接 Notion。','buttons':[],'notes':[],
        }
    if 状态名=='waiting-authorization':
        缺凭据='reason' in 状态 and 状态['reason']=='missing'
        连接命令={'kind':'start','operation':'connect'}
        if 缺凭据:
            标题,细节,按钮词='未连接','连接 Notion 账号后，可以在对话中搜索、读取和编辑你授权的页面与数据库。','连接 Notion'
        else:
            原因=状态['reason'] if 'reason' in 状态 else None
            if 原因=='rejected':
                细节='Notion 不再接受当前授权，请重新连接。'
            elif 原因=='scope':
                细节='当前授权缺少所需权限。重新连接时，请在 Notion 中确认权限。'
            elif 原因=='expired':
                细节='授权已过期，请重新连接。'
            else:
                细节='授权与当前设置不再匹配，请重新连接。'
            标题,按钮词='需要重新连接','重新连接'
        区块={
            'phase':'disconnected','status':标题,'badge':标题,
            'detail':细节,
            'buttons':[{'label':按钮词,'command':连接命令,'variant':'primary'}],
            'connect':连接命令,'notes':[],
        }
        区块.update(失败)
        return 区块
    可重试=状态名=='closed' or (
        状态名=='failed' and ('reason' not in 状态 or 状态['reason'] not in ('cleanup','unclosed-generation'))
    )
    按钮=[]
    if 可重试:
        按钮=[{'label':'重试','command':{'kind':'start','operation':'retry'}}]
    区块={
        'phase':'unavailable','status':'暂时无法连接','badge':'暂时无法连接',
        'detail':'已保留现有授权，可以稍后重试。','buttons':按钮,'notes':[],
    }
    区块.update(失败)
    return 区块


class notion插件:
    '登记 MCP 服务器、系统提示引导，以及插件页账号'
    依赖=['mcpManager','systemPrompt']
    Config=Notion配置

    def __init__(自身,上下文:上下文,配置值:Notion配置):
        '记下上下文与已校验的配置'
        自身.上下文=上下文
        自身.配置值=配置值

    def 初始化(自身):
        上下文=自身.上下文
        部署=自身.配置值
        上下文.mcpManager.登记(服务器名,{
            'transport':'streamable-http',
            'url':部署.地址,
            'oauth':{'credentialKey':凭据键},
            'toolLoading':部署.加载,
        })
        上下文.systemPrompt.段落(
            服务器名,
            上下文.systemPrompt.获取段落顺序('MCP_SERVERS'),
            引导,
        )
        def 挂账号(作用域:上下文):
            def 装()->object:
                return 作用域.mcpAccounts.登记(
                    服务器名,
                    '@deepseek-ai/dsh-notion',
                    操作表,
                    展示账号,
                )
            作用域.副作用(装,'notion: Plugins page account')
        上下文.inject(['mcpAccounts'],挂账号)

default=notion插件
