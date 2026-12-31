from __future__ import annotations
lazy from typing import TYPE_CHECKING as 仅类型检查
lazy from ...依赖.cordis import 服务
lazy from . import (
    类型,
)
if 仅类型检查:
    from ...依赖.cordis import 上下文

__all__=['包名','合并平台Cookie','桌面客户端头','deepseek账号']

包名='@deepseek-ai/dsh-deepseek-account'

class deepseek账号(服务):
    '账号操作面；仅宿主可取请求凭证'
    def __init__(自身,上下文:上下文):
        '登记为 deepseekAccount'
        super().__init__(上下文,'deepseekAccount')

    def 获取状态(自身)->object:
        '读已存账号与最近登录尝试，不含凭证'
        raise NotImplementedError('deepseekAccount.获取状态')

    def 获取配置档(自身)->object|None:
        '独立查询配置档；已登出或授予已更换时为 None'
        raise NotImplementedError('deepseekAccount.获取配置档')

    def 获取平衡(自身)->object|None:
        '独立查询钱包余额；已登出或授予已更换时为 None'
        raise NotImplementedError('deepseekAccount.获取平衡')

    def 开始登录(自身,区域:object,回调来源:object,登录来源:object)->object:
        '加入在途尝试或启动浏览器授权，不等待批准'
        raise NotImplementedError('deepseekAccount.开始登录')

    def 登出(自身):
        '去掉本地授予并后台吊销；远端失败不恢复授予'
        raise NotImplementedError('deepseekAccount.登出')

    def 监视(自身)->object:
        '含完整初值的快照流'
        raise NotImplementedError('deepseekAccount.监视')

    def 解析令牌(自身,网址:str):
        '尚无登录实现，必须返回 None，否则每次模型请求都会失败'
        return None

    def 解析请求凭证(自身,网址:str)->dict|None:
        '仅为提供方允许的推理来源签发请求凭证；其它来源或已登出为 None'
        raise NotImplementedError('deepseekAccount.解析请求凭证')

    def 获取平台会话(自身)->object|None:
        '读配置平台来源上的宿主凭证快照；已登出为 None'
        raise NotImplementedError('deepseekAccount.获取平台会话')

def 合并平台Cookie(基底:str,覆盖:str)->str:
    '按区分大小写的名字合并 Cookie 对，覆盖方优先'
    表={}
    for 头 in (基底,覆盖):
        for 对 in 头.split(';'):
            分隔=对.find('=')
            if 分隔<1:
                continue
            表[对[0:分隔].strip()]=对[分隔+1:].strip()
    return '; '.join(名+'='+值 for 名,值 in 表.items())

def 桌面客户端头(平台:str|None)->dict:
    '识别原生桌面请求；None 表示非桌面，不改请求'
    if 平台 is None:
        return {}
    return {'x-client-platform':'desktop-win' if 平台=='win32' else 'desktop-mac'}

default=deepseek账号
