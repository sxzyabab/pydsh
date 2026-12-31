'检查、连接与退出飞书 CLI 默认账号'
from __future__ import annotations
lazy import json,re
lazy from ...连接器.命令行账号 import 运行选项
lazy from .展示 import 飞书账号

__all__=['执行操作']

配置链接=re.compile(r'^\s*(https://\S+)\s*$')
已退出={'missing','not_configured','needs_refresh'}

class 飞书账号工具:
    '飞书 CLI 的 JSON 解析、账号发布与状态检查'

    @staticmethod
    def 解析json(参数:list,输出:str)->object:
        '把 CLI 输出解成 JSON。不是合法 JSON 时抛 RuntimeError'
        try:
            return json.loads(输出)
        except (TypeError,ValueError,json.JSONDecodeError) as 错误:
            raise RuntimeError('lark-cli '+' '.join(参数)+' returned invalid JSON') from 错误

    @staticmethod
    def 记录(控制:object,账号:飞书账号,开放标识:object=None)->tuple:
        '把账号发布给控制面，并交回账号与开放标识'
        控制.发布(账号)
        return 账号,开放标识

    @staticmethod
    def 检查(控制:object)->tuple:
        '向 CLI 查询当前账号状态并发布'
        参数=['auth','status','--verify','--json']
        结果=控制.运行('auth-status',参数)
        if 结果.退出码!=0:
            体=飞书账号工具.解析json(参数,结果.标准错误)
            if not (type(体) is dict and 'ok' in 体 and 体['ok'] is False and 'error' in 体 and type(体['error']) is dict and 'subtype' in 体['error'] and 体['error']['subtype']=='not_configured'):
                raise RuntimeError('feishu: auth status failed')
            return 飞书账号工具.记录(控制,飞书账号('unconfigured'))
        状态=飞书账号工具.解析json(参数,结果.标准输出)
        if type(状态) is not dict or 'appId' not in 状态 or not isinstance(状态['appId'],str) or not 状态['appId']:
            raise RuntimeError('feishu: auth status failed')
        身份=状态['identities'] if 'identities' in 状态 and type(状态['identities']) is dict else {}
        用户=身份['user'] if 'user' in 身份 and type(身份['user']) is dict else {}
        应用=状态['appId']
        if 'available' in 用户 and 用户['available'] and 'verified' in 用户 and 用户['verified'] is True:
            用户名=用户['userName'] if 'userName' in 用户 and 用户['userName'] else None
            账号=飞书账号('connected',应用,用户名)
        else:
            用户状态=用户['status'] if 'status' in 用户 else None
            账号=飞书账号('signed-out' if 用户状态 in 已退出 else 'unverified',应用)
        开放标识=用户['openId'] if 'openId' in 用户 else None
        return 飞书账号工具.记录(控制,账号,开放标识)

def 链接应用(控制:object):
    控制.阶段('configuring')
    已提供=False
    def 行(流:str,文本:str):
        nonlocal 已提供
        if 流=='stderr' and not 已提供:
            匹配=配置链接.match(文本)
            if 匹配 is not None:
                已提供=控制.提供链接(匹配.group(1))
    设置=控制.运行('config-init',['config','init','--new'],运行选项(True,行))
    if 设置.退出码!=0:
        raise RuntimeError('feishu: config init failed')
    控制.阶段('checking')
    账号,_开放=飞书账号工具.检查(控制)
    if 账号.状态=='unconfigured':
        raise RuntimeError('feishu：config init 之后没有应用')

def 登录(控制:object):
    控制.阶段('authorizing')
    完成事件=None
    def 行(流:str,文本:str):
        nonlocal 完成事件
        if 流!='stdout' or not 文本.startswith('{'):
            return
        try:
            事件=json.loads(文本)
        except (TypeError,ValueError,json.JSONDecodeError):
            return
        if type(事件) is dict and 'event' in 事件 and 事件['event']=='device_authorization' and 'verification_uri_complete' in 事件 and isinstance(事件['verification_uri_complete'],str):
            控制.提供链接(事件['verification_uri_complete'])
        if type(事件) is dict and 'event' in 事件 and 事件['event']=='authorization_complete' and 'user_open_id' in 事件 and isinstance(事件['user_open_id'],str):
            完成事件=事件
    登录结果=控制.运行('auth-login',['auth','login','--json'],运行选项(True,行))
    if 完成事件 is None or (登录结果.退出码!=0 and not (登录结果.退出码==3 and 'missing' in 完成事件 and 完成事件['missing'])):
        raise RuntimeError('feishu：auth login 没有完成')
    控制.阶段('verifying')
    账号,开放标识=飞书账号工具.检查(控制)
    if 账号.状态!='connected' or 开放标识!=完成事件['user_open_id']:
        raise RuntimeError('feishu：登录未能通过核验')

def 执行操作(种类:str,控制:object):
    '完成一次账号操作'
    if 种类=='check':
        飞书账号工具.检查(控制)
        return
    if 种类=='link-app':
        链接应用(控制)
        return
    if 种类=='sign-in':
        登录(控制)
        return
    if 种类=='sign-out':
        控制.阶段('signing-out')
        结果=控制.运行('auth-logout',['auth','logout','--json'])
        if 结果.退出码!=0:
            raise RuntimeError('feishu: auth logout failed')
        飞书账号工具.检查(控制)
        return
    raise ValueError(f'feishu: unknown operation {种类}')
