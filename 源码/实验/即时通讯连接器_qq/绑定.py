'QQ 机器人绑定：扫码创建或绑定一个人的机器人，再把凭据交给调用方。平台交来的密钥是 AES-256-GCM 密文，这里用 cryptography 包的 AESGCM 解密，不手写分组密码'
from __future__ import annotations

__all__=['绑定来源','绑定主机','提交者','系统等待','轮询间隔毫秒','已绑定','已过期']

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
