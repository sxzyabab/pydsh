'JSON-RPC 2.0 的消息构造与分类。带 id 和 method 是请求，只有 id 是响应，只有 method 是通知'
from __future__ import annotations
__all__=[
    '构造jsonrpc请求','构造jsonrpc通知','构造jsonrpc成功响应','构造jsonrpc错误响应','分类jsonrpc消息',
]#公开面结束

def 构造jsonrpc请求(标识:object,方法:str,参数:object)->dict:
    '出站请求。params 始终写入，即使是空对象'
    return {'jsonrpc':'2.0','id':标识,'method':方法,'params':参数}#字段顺序与上游 request 一致

def 构造jsonrpc通知(方法:str,参数:object=None)->dict:
    '出站通知没有 id。参数为 None 表示调用方省略了 params，线上不出现该成员'
    if 参数 is None:
        return {'jsonrpc':'2.0','method':方法}
    return {'jsonrpc':'2.0','method':方法,'params':参数}#显式参数原样写入，包括空对象

def 构造jsonrpc成功响应(标识:object,结果:object)->dict:
    '成功响应。结果是 None 时仍写 result，线上为 null'
    return {'jsonrpc':'2.0','id':标识,'result':结果}

def 构造jsonrpc错误响应(标识:object,码:object,消息:str)->dict:
    '错误响应。码允许为 None，ACP 会把没有 code 的线路错误原样放进来'
    return {'jsonrpc':'2.0','id':标识,'error':{'code':码,'message':消息}}#不含 data

def 分类jsonrpc消息(消息:object)->str:
    '按上游 handleLine 的次序分类。id 只认字符串和数字，布尔不算数字'
    if type(消息) is not dict:#不用 isinstance：数组、子类和标量都不是一条消息
        return '无效'
    有标识='id' in 消息#键缺失和值为 null 要分开
    标识=消息['id'] if 有标识 else None
    方法=消息['method'] if 'method' in 消息 else None
    标识可用=有标识 and not isinstance(标识,bool) and isinstance(标识,(str,int,float))
    方法可用=isinstance(方法,str)
    if 标识可用 and 方法可用:#请求先于只有 id 的响应
        return '请求'
    if 标识可用:
        return '响应'#带 error 或 result 都算
    if 方法可用:#不要求 jsonrpc 字段
        return '通知'
    return '无效'
