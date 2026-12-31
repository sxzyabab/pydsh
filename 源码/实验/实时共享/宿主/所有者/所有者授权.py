'所有者授权的宿主这一半。校验值不出进程，浏览器只带回一次性代码'
from __future__ import annotations
lazy import hashlib
lazy import secrets
lazy from urllib.parse import urlencode,urlsplit,urlunsplit
lazy from .....基础设施.通用工具 import 当前毫秒
lazy from ..线路json import 线路json工具
__all__=['所有者授权','所有者授权网址','事务不认识','授权过期','来源不符','中继已变','实例已变']

class 授权失败:
    '这一次所有者授权没有完成'

class 事务不认识(授权失败):
    '没有这张还没用完的票'

class 授权过期(授权失败):
    '票过期了'

class 来源不符(授权失败):
    '浏览器来源和开票时不一样'

class 中继已变(授权失败):
    '中继地址和开票时不一样'

class 实例已变(授权失败):
    '实例和开票时不一样'

默认寿命毫秒=5*60*1000

def 所有者授权网址(输入:dict)->str:
    '浏览器在中继自己的源上打开的登录地址'
    分段=urlsplit(输入['relay']+'/__liveshare/owner-authorize')
    查询=urlencode([
        ('state',输入['state']),
        ('code_challenge',输入['challenge']),
        ('instance',输入['instanceKey']),
        ('origin',输入['origin']),
    ])
    return urlunsplit((分段.scheme,分段.netloc,分段.path,查询,''))

class 所有者授权:
    '内存里的事务。重启之后未完成的授权作废'
    def __init__(自身,选项:dict|None=None):
        '可以换时钟和寿命。正式运行用默认'
        if 选项 is None:
            选项={}
        自身.选项=选项
        自身.待定={}

    def 现在(自身)->int|float:
        '判定过期用的时钟'
        时钟=自身.选项.get('now')
        if 时钟 is None:
            return 当前毫秒()
        return 时钟()

    def 开始(自身,输入:dict)->dict:
        '校验值留在这里，只把 S256 挑战交出去'
        自身._清扫()
        验证器=线路json工具.编码base64网址(secrets.token_bytes(32))
        挑战=线路json工具.编码base64网址(hashlib.sha256(验证器.encode('utf-8')).digest())
        事务={
            'state':线路json工具.编码base64网址(secrets.token_bytes(16)),
            'verifier':验证器,
            'challenge':挑战,
            'relay':输入['relay'],
            'instanceKey':输入['instanceKey'],
            'origin':输入['origin'],
            'expiresAt':自身.现在()+(自身.选项['ttlMs'] if 'ttlMs' in 自身.选项 else 默认寿命毫秒),
        }
        自身.待定[事务['state']]=事务
        return 事务

    def 完成(自身,输入:dict)->object:
        '每一项绑定都再对一次。对不上就留着，好让同一次尝试重试'
        事务=自身.待定.get(输入['state'])
        if 事务 is None:
            return 事务不认识()
        if 自身.现在()>=事务['expiresAt']:
            del 自身.待定[事务['state']]
            return 授权过期()
        if 输入.get('origin') is None or 输入['origin']!=事务['origin']:
            return 来源不符()
        if 输入['relay']!=事务['relay']:
            return 中继已变()
        if 输入['instanceKey']!=事务['instanceKey']:
            return 实例已变()
        del 自身.待定[事务['state']]
        return {'ok':True,'completed':{'relay':事务['relay'],'instanceKey':事务['instanceKey'],'verifier':事务['verifier']}}

    def _清扫(自身):
        '丢掉已经过期的事务'
        现在=自身.现在()
        for 标识,事务 in list(自身.待定.items()):
            if 现在>=事务['expiresAt']:
                del 自身.待定[标识]
