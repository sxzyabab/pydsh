'用工人签发的令牌关联进程间请求。中继重连后复用数字 id 也不会撞上'
from __future__ import annotations
lazy import uuid
lazy from ....基础设施.通用工具 import 当前毫秒
__all__=['待定远程调用']

class 待定远程调用:
    '同一套接字上的 id 必须先取消才能再用'
    def __init__(自身):
        '令牌表和按套接字分的表都空着'
        自身.令牌表={}
        自身.所有者表={}

    def 添加(自身,分享标识:str,标识:object,所有者:object)->dict:
        '登记一条请求并签发新的进程间令牌'
        请求={'token':str(uuid.uuid4()),'shareId':分享标识,'id':标识,'owner':所有者,'since':当前毫秒()}
        标识表=自身.所有者表.get(所有者)
        if 标识表 is None:
            标识表={}
            自身.所有者表[所有者]=标识表
        if 标识 in 标识表:
            raise RuntimeError('这个套接字上已有待处理的中继请求 id')
        标识表[标识]=请求
        自身.令牌表[请求['token']]=请求
        return 请求

    def 取走(自身,回答:dict)->dict|None:
        '令牌、分享和中继 id 全部对上才拿走。过期或不匹配的回答没有请求'
        请求=自身.令牌表.get(回答['token'])
        if 请求 is None or 请求['shareId']!=回答['shareId'] or 请求['id']!=回答['id']:
            return None
        return 自身.取消(请求['owner'],请求['id'])

    def 取消(自身,所有者:object,标识:object)->dict|None:
        '去掉这一条套接字上的请求。已经结算过就没有'
        标识表=自身.所有者表.get(所有者)
        if 标识表 is None:
            return None
        请求=标识表.get(标识)
        if 请求 is None:
            return None
        del 自身.令牌表[请求['token']]
        del 标识表[标识]
        if len(标识表)==0:
            del 自身.所有者表[所有者]
        return 请求

    def 清空(自身,所有者:object)->list:
        '套接字关掉时拿走它上面的全部请求'
        标识表=自身.所有者表.get(所有者)
        if 标识表 is None:
            return []
        请求表=list(标识表.values())
        for 请求 in 请求表:
            自身.令牌表.pop(请求['token'],None)
        del 自身.所有者表[所有者]
        return 请求表
