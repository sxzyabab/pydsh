'管理器条目：补齐缺省、校验传输与字段组合、转成 mcp 客户端配置'
from __future__ import annotations
lazy from dataclasses import dataclass as 数据类
lazy from ...工具.超时 import 定时器延迟上限毫秒
lazy from ..mcp客户端 import 默认最大指令字节,标准输入配置,流式http配置
lazy from .异常 import mcp管理器错误

__all__=['默认启动超时毫秒','条目工具','转客户端配置','服务器条目']

默认启动超时毫秒=30000#条目没写 startupTimeoutMs 时的上限

规范条目字段=(
    'transport','command','args','env','cwd','url','headers','enabled',
    'toolCallTimeoutMs','startupTimeoutMs','closeTimeoutMs','reconnect',
    'toolLoading','oauth',
)#条目允许的键。多出的键一律拒绝


@数据类(frozen=True)
class 服务器条目:
    '一条规范化后的 mcp 服务器条目。两种传输共用的字段都填好，专属字段留空串或空表'
    传输:str
    命令:str=''
    参数:tuple=()
    环境:tuple=()
    工作目录:str=''
    网址:str=''
    请求头:tuple=()
    是否启用:bool=True
    启动超时毫秒:int=默认启动超时毫秒
    工具加载:str='eager'
    工具调用超时毫秒:int=None
    关闭超时毫秒:int=None
    重连:object=None
    授权:object=None


class 条目工具:
    '条目规范化、条目表校验与超时范围校验'
    @staticmethod
    def 规范化条目(名:str,条目:object)->服务器条目:
        '把一条配置或登记补成完整形状。缺省按上游给，多余键拒绝'
        if not isinstance(条目,dict):
            raise mcp管理器错误(f'servers.{名} 必须是对象')
        for 键 in 条目:
            if 键 not in 规范条目字段:
                raise mcp管理器错误(f'servers.{名}.{键} 不是可识别的字段')
        传输=条目['transport'] if 'transport' in 条目 else None
        if 传输 not in ('stdio','streamable-http'):
            raise mcp管理器错误(f'servers.{名}.transport 只能是 stdio 或 streamable-http')
        return 服务器条目(
            传输=传输,
            命令=条目['command'] if 'command' in 条目 else '',
            参数=tuple(条目['args'] if 'args' in 条目 else ()),
            环境=tuple(sorted((条目['env'] if 'env' in 条目 else {}).items())),
            工作目录=条目['cwd'] if 'cwd' in 条目 else '',
            网址=条目['url'] if 'url' in 条目 else '',
            请求头=tuple(sorted((条目['headers'] if 'headers' in 条目 else {}).items())),
            是否启用=条目['enabled'] if 'enabled' in 条目 else True,
            启动超时毫秒=条目['startupTimeoutMs'] if 'startupTimeoutMs' in 条目 else 默认启动超时毫秒,
            工具加载=条目['toolLoading'] if 'toolLoading' in 条目 else 'eager',
            工具调用超时毫秒=条目['toolCallTimeoutMs'] if 'toolCallTimeoutMs' in 条目 else None,
            关闭超时毫秒=条目['closeTimeoutMs'] if 'closeTimeoutMs' in 条目 else None,
            重连=条目['reconnect'] if 'reconnect' in 条目 else None,
            授权=条目['oauth'] if 'oauth' in 条目 else None,
        )

    @staticmethod
    def 校验条目表(条目表:dict):
        '逐条校验。坏条目在写入处就被拒绝，而不是悄悄把服务器禁用'
        已用授权键=set()
        for 名,条目 in 条目表.items():
            条目工具.校验超时(f'servers.{名}.startupTimeoutMs',条目.启动超时毫秒)
            for 键,值 in (('toolCallTimeoutMs',条目.工具调用超时毫秒),('closeTimeoutMs',条目.关闭超时毫秒)):
                if 值 is not None:
                    条目工具.校验超时(f'servers.{名}.{键}',值)
            if 条目.工具加载 not in ('eager','on-demand'):
                raise mcp管理器错误(f'servers.{名}.toolLoading 只能是 eager 或 on-demand')
            _校验授权(名,条目,已用授权键)
            _校验传输(名,条目)

    @staticmethod
    def 校验超时(路径:str,值:object):
        '超时必须落在定时器能表达的范围内'
        if isinstance(值,bool) or not isinstance(值,int) or 值<1 or 值>定时器延迟上限毫秒:
            raise mcp管理器错误(f'{路径} 必须是 1 到 {定时器延迟上限毫秒} 的整数')


def _校验授权(名:str,条目:服务器条目,已用授权键:set):
    'OAuth 只能配在 streamable-http 上，且同一凭据键不许两台服务器共用'
    授权=条目.授权
    if 授权 is None:
        return
    if 条目.传输!='streamable-http':
        raise mcp管理器错误(f'servers.{名}：OAuth 只能配在 streamable-http 上')
    授权键=授权['credentialKey'] if type(授权) is dict and 'credentialKey' in 授权 else None
    if not isinstance(授权键,str) or 授权键=='':
        raise mcp管理器错误(f'servers.{名}.oauth.credentialKey 必须是非空字符串')
    if 授权键 in 已用授权键:
        raise mcp管理器错误(f'servers.{名}.oauth.credentialKey 已经被别的服务器占用')
    已用授权键.add(授权键)


def _校验传输(名:str,条目:服务器条目):
    '两种传输各自的字段组合。另一种传输的字段必须为空'
    路径=f'servers.{名}'
    if 条目.传输=='stdio':
        if 条目.命令=='':
            raise mcp管理器错误(f'{路径}：stdio 服务器必须有 command')
        if 条目.网址!='':
            raise mcp管理器错误(f'{路径}：url 不是 stdio 的字段')
        if len(条目.请求头)>0:
            raise mcp管理器错误(f'{路径}：headers 不是 stdio 的字段')
        return
    if 条目.网址=='':
        raise mcp管理器错误(f'{路径}：streamable-http 服务器必须有 url')
    if 条目.命令!='':
        raise mcp管理器错误(f'{路径}：command 不是 streamable-http 的字段')
    if len(条目.参数)>0:
        raise mcp管理器错误(f'{路径}：args 不是 streamable-http 的字段')
    if len(条目.环境)>0:
        raise mcp管理器错误(f'{路径}：env 不是 streamable-http 的字段')
    if 条目.工作目录!='':
        raise mcp管理器错误(f'{路径}：cwd 不是 streamable-http 的字段')


def 转客户端配置(名:str,条目:服务器条目):
    '把管理器条目转成 mcp 客户端的已校验配置'
    共享={
        'serverName':名,
        'failOnStartupError':False,#连接失败走状态，不让管理器启动崩掉
        'maxInstructionBytes':默认最大指令字节,#条目字段里没有这一项，始终取 mcp 客户端默认值
    }
    for 键,值 in (('toolCallTimeoutMs',条目.工具调用超时毫秒),('reconnect',条目.重连)):
        if 值 is not None:
            共享[键]=值
    if 条目.传输=='stdio':
        return 标准输入配置(
            command=条目.命令,
            args=list(条目.参数),
            env=dict(条目.环境),
            cwd=条目.工作目录,
            **共享,
        )
    return 流式http配置(
        url=条目.网址,
        headers=dict(条目.请求头),
        **共享,
    )
