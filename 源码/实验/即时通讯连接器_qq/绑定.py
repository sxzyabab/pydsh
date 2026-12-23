'QQ 机器人绑定：扫码创建或绑定一个人的机器人，再把凭据交给调用方。平台交来的密钥是 AES-256-GCM 密文，这里用 cryptography 包的 AESGCM 解密，不手写分组密码'
from __future__ import annotations
from collections.abc import Callable as 可调用
import base64,secrets
from urllib.parse import urlencode
from cryptography.hazmat.primitives.ciphers.aead import AESGCM as 认证加密
from .异常 import 即时通讯连接器qq错误

__all__=['绑定来源','绑定页面地址','解密密钥','绑定机器人','提交者','系统等待','轮询间隔毫秒']

绑定主机='https://q.qq.com'
绑定来源='dsh-qqbot'
轮询间隔毫秒=2000
已绑定=2
已过期=3


class 提交者:
    '一条绑定请求的 JSON POST。不论 HTTP 状态都交回解码后的 JSON 体'

    def 提交(自身,地址:str,数据:dict,超时毫秒:int|float)->object:
        '发一份 JSON'
        raise NotImplementedError('提交者.提交')


class 系统等待:
    '轮询之间的计时'

    def 等待(自身,毫秒:int|float):
        '等一段时间'
        raise NotImplementedError('系统等待.等待')


def 绑定页面地址(任务标识:str)->str:
    '一个绑定任务的页面'
    return 绑定主机+'/qqbot/openclaw/connect.html?'+urlencode({
        'task_id':任务标识,
        'source':绑定来源,
        '_wv':'2',
    })


def 解密密钥(密文:str,密钥:bytes)->str:
    '解密一个已绑定机器人的密钥：base64 的 IV(12 字节)、密文与认证标签(16 字节)'
    try:
        字节=base64.b64decode(密文,validate=True)
    except ValueError as 错误:
        raise 即时通讯连接器qq错误(f'绑定的 QQ 机器人密钥不是合法 base64：{错误}') from None
    if len(字节)<28:
        raise 即时通讯连接器qq错误('绑定的 QQ 机器人密钥被截断')
    try:
        明文=认证加密(密钥).decrypt(字节[:12],字节[12:],None)
    except Exception as 错误:
        #标签对不上就是密文坏了，或者密钥不是这一条任务的；两种都是这份密钥不可用
        raise 即时通讯连接器qq错误(f'绑定的 QQ 机器人密钥无法解密：{错误}') from None
    return 明文.decode('utf-8')


def 绑定机器人(提交:提交者,等待:系统等待,通告页:可调用,超时毫秒:int|float)->dict:
    '让人类扫一次码绑定一个机器人，交回它的凭据。任务过期就换一张新页面重来'
    while True:
        密钥=secrets.token_bytes(32)
        创建=提交.提交(绑定主机+'/lite/create_bind_task',
            {'key':base64.b64encode(密钥).decode('ascii')},超时毫秒)
        任务标识=任务标识之(创建)
        if 任务标识 is None:
            raise 即时通讯连接器qq错误(f'QQ 绑定任务无法创建：{创建原因(创建)}')
        通告页(绑定页面地址(任务标识))
        已绑=轮询(提交,等待,任务标识,密钥,超时毫秒)
        if 已绑 is not None:
            return 已绑


def 任务标识之(创建:object)->str|None:
    '创建回答里的任务 id；回答不可读或状态码非零就是 None'
    if not isinstance(创建,dict) or 创建.get('retcode')!=0:
        return None
    数据=创建.get('data')
    if not isinstance(数据,dict):
        return None
    return 数据.get('task_id')


def 创建原因(创建:object)->str:
    '创建失败的原因文本'
    if not isinstance(创建,dict):
        return '响应不符合预期'
    if 创建.get('msg') is not None:
        return 创建['msg']
    return 'retcode '+str(创建.get('retcode'))


def 轮询(提交:提交者,等待:系统等待,任务标识:str,密钥:bytes,超时毫秒:int|float)->dict|None:
    '轮询一个任务直到绑定（交回凭据）或过期（交回 None）'
    while True:
        try:
            回答=提交.提交(绑定主机+'/lite/poll_bind_result',{'task_id':任务标识},超时毫秒)
        except 即时通讯连接器qq错误:
            回答=None
        if not isinstance(回答,dict) or 回答.get('retcode')!=0:
            #失败、被拒或读不懂的轮询按平台自己的客户端那样同间隔重试
            等待.等待(轮询间隔毫秒)
            continue
        数据=回答.get('data') or {}
        状态=数据.get('status')
        if 状态==已过期:
            return None
        if 状态==已绑定:
            应用标识=数据.get('bot_appid')
            密文=数据.get('bot_encrypt_secret')
            if 应用标识 is None or len(str(应用标识))==0 or not 密文:
                raise 即时通讯连接器qq错误('QQ 绑定回答没有带上机器人凭据')
            结果={'appId':str(应用标识),'secret':解密密钥(密文,密钥)}
            if 数据.get('user_openid'):
                结果['openId']=数据['user_openid']
            return 结果
        等待.等待(轮询间隔毫秒)
