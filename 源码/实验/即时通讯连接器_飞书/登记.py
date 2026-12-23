'飞书与 Lark 应用登记：人类扫码创建新应用时跑的设备流，与官方 SDK 和 CLI 一致'
from __future__ import annotations
import threading
from urllib.parse import urlencode,urlsplit
from ...基础设施.通用工具 import 当前毫秒
from .异常 import (
    即时通讯连接器飞书错误,
    即时通讯连接器飞书协议错误,
    即时通讯连接器飞书过期,
    即时通讯连接器飞书被拒,
)
from .清单 import 平台主机表,编码附加项

__all__=['登记来源','登记页','登记应用','登记选项','提交者','等待者','系统等待']

登记来源='deepseek-harness'
登记路径='/oauth/v1/app/registration'
默认间隔秒=5
默认过期秒=600
最长间隔毫秒=60000


class 提交者:
    '一条登记请求的表单 POST。不论 HTTP 状态都交回解码后的 JSON 体'

    def 提交(自身,地址:str,表单:dict,超时毫秒:int|float)->object:
        '发一份表单'
        raise NotImplementedError('提交者.提交')


class 等待者:
    '轮询之间的等待'

    def 现在(自身)->int|float:
        '当前纪元毫秒'
        raise NotImplementedError('等待者.现在')

    def 等待(自身,毫秒:int|float):
        '等一段时间'
        raise NotImplementedError('等待者.等待')


class 系统等待(等待者):
    '系统时钟与定时器'

    def 现在(自身)->int|float:
        '当前纪元毫秒'
        return 当前毫秒()

    def 等待(自身,毫秒:int|float):
        '在调用线程上睡一段。等的是人扫码，不需要别的线程在等待期间干活'
        threading.Event().wait(毫秒/1000.0)


def 登记页(地址:str,用户码:str,过期时刻:int|float)->dict:
    '人类要打开或扫描的那个页面'
    return {'url':地址,'userCode':用户码,'expiresAt':过期时刻}


def 登记选项(平台:str,名称:str,项:dict,提交:object,等待:object,通告页:object)->dict:
    '一次登记需要的全部输入'
    return {
        'platform':平台,
        'name':名称,
        'items':项,
        'post':提交,
        'clock':等待,
        'onPage':通告页,
    }


def 登记应用(选项:dict)->dict:
    '让人类扫一次码创建一个应用，交回它的凭据'
    #先 begin，拿到设备码、用户码和过期时间
    平台=选项['platform']
    提交=选项['post']
    时钟=选项['clock']
    开始=提交.提交(端点('feishu'),{
        'action':'begin',
        'archetype':'PersonalAgent',
        'auth_method':'client_secret',
        'request_user_info':'open_id tenant_brand',
    },选项.get('timeoutMs',30000))
    if not isinstance(开始,dict) or 开始.get('error') is not None:
        raise 即时通讯连接器飞书协议错误('飞书应用登记无法开始：'+开始原因之(开始))
    if not 开始.get('device_code') or not 开始.get('user_code'):
        raise 即时通讯连接器飞书协议错误('飞书应用登记无法开始：响应没有带上设备码或用户码')
    设备码=开始['device_code']
    用户码=开始['user_code']
    过期秒=开始.get('expire_in')
    if 过期秒 is None:
        过期秒=开始.get('expires_in')
    过期秒=正数之(过期秒,默认过期秒)
    过期时刻=时钟.现在()+过期秒*1000
    #只用回答里的路径与查询：页面永远开在所选产品自己的主机上
    完整=开始.get('verification_uri_complete')
    路径='/page/launcher'
    查询=''
    if 完整 is not None:
        拆开=urlsplit(完整)
        路径=拆开.path
        查询='?'+拆开.query if len(拆开.query)>0 else ''
    参数=[
        ('user_code',用户码),
        ('from','sdk'),
        ('tp','sdk'),
        ('source',登记来源),
        ('name',选项['name']),
        ('createOnly','true'),
        ('addons',编码附加项(选项['items'])),
    ]
    页面=平台主机表[平台]['open']+路径+(查询+'&' if len(查询)>0 else '?')+urlencode(参数)
    选项['onPage'](登记页(页面,用户码,过期时刻))

    间隔毫秒=正数之(开始.get('interval'),默认间隔秒)*1000
    #轮询到签发凭据、拒绝或过期；租户品牌变了就换产品
    轮询平台='feishu'
    已切换=False
    首轮=True
    while True:
        if not 首轮:
            时钟.等待(间隔毫秒)
        首轮=False
        if 时钟.现在()>=过期时刻:
            raise 即时通讯连接器飞书过期('飞书应用登记在确认之前就过期了')
        try:
            回答=提交.提交(端点(轮询平台),{'action':'poll','device_code':设备码},选项.get('timeoutMs',30000))
        except 即时通讯连接器飞书错误:
            回答=None
        if not isinstance(回答,dict):
            #失败或读不懂的轮询重试到过期，每次慢一点
            间隔毫秒=min(间隔毫秒+1000,最长间隔毫秒)
            continue
        用户=回答.get('user_info') or {}
        品牌=品牌之(用户.get('tenant_brand'))
        if not 已切换 and 品牌 is not None and 品牌!=轮询平台:
            轮询平台=品牌
            已切换=True
            首轮=True
            continue
        错误=回答.get('error')
        if 错误 is None:
            if not 回答.get('client_id') or not 回答.get('client_secret'):
                continue
            if 品牌 is not None and 品牌!=轮询平台:
                raise 即时通讯连接器飞书协议错误(
                    f'飞书应用登记在 {轮询平台} 上签发了凭据，而租户属于 {品牌}')
            return {'appId':回答['client_id'],'secret':回答['client_secret'],
                'openId':用户.get('open_id'),'platform':轮询平台}
        if 错误=='authorization_pending':
            continue
        if 错误=='slow_down':
            间隔毫秒=min(间隔毫秒+5000,最长间隔毫秒)
            continue
        if 错误=='access_denied':
            raise 即时通讯连接器飞书被拒('飞书应用登记被拒绝')
        if 错误 in ('expired_token','invalid_grant'):
            raise 即时通讯连接器飞书过期('飞书应用登记在确认之前就过期了')
        原因=回答.get('error_description') or 错误
        raise 即时通讯连接器飞书协议错误(f'飞书应用登记失败：{原因}')


def 端点(平台:str)->str:
    '某个产品账号主机下的登记端点'
    return 平台主机表[平台]['accounts']+登记路径


def 开始原因之(开始:object)->str:
    '开始回答里给出的原因，没给就说明响应不符合预期'
    if not isinstance(开始,dict):
        return '响应不符合预期'
    原因=开始.get('error_description')
    if 原因 is None:
        原因=开始.get('error')
    if 原因 is None:
        return '响应不符合预期'
    return str(原因)


def 品牌之(值:object)->str|None:
    '租户品牌只认这两个'
    if 值 in ('feishu','lark'):
        return 值
    return None


def 正数之(值:object,缺省:int|float)->int|float:
    '协议给出的正数，否则用缺省'
    if isinstance(值,(int,float)) and not isinstance(值,bool) and 值>0:
        return 值
    return 缺省
