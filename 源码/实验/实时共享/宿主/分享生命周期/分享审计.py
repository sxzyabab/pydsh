'所有者读中继审计：把请求转给分享所在的中继，并解析审计回答'
from __future__ import annotations
import json
from urllib.parse import urlencode,urlsplit,urlunsplit
from .....工具.值 import 是否json值
from ..线路json import 是记录

__all__=[]

默认内容类型='application/json; charset=utf-8'

def 经分享读中继(分享:object,路径:str)->dict:
    '把审计读转到这份分享所在的中继。连不上就回答不可用'
    分段=urlsplit(分享.中继+'/'+路径)
    查询=urlencode([('shareId',分享.分享标识)])
    网址=urlunsplit((分段.scheme,分段.netloc,分段.path,查询,''))
    try:
        import urllib.request
        要求=urllib.request.Request(网址,headers={'authorization':'Bearer '+分享.网关令牌})
        with urllib.request.urlopen(要求,timeout=30) as 应答:
            类型=应答.headers.get('content-type') or 默认内容类型
            文本=应答.read().decode('utf-8')
            return {'ok':200<=应答.status<300,'status':应答.status,'contentType':类型,'text':文本}
    except Exception as 错误:
        状态=getattr(错误,'code',None)
        if isinstance(状态,int) and 100<=状态<=599:
            类型=默认内容类型
            try:
                文本=错误.read().decode('utf-8')
            except Exception:
                文本=''
            return {'ok':False,'status':状态,'contentType':类型,'text':文本}
        return {'ok':False,'status':502,'contentType':默认内容类型,'text':json.dumps({'error':'relay-unavailable'})}

def 读分享审计(正文:str)->dict|None:
    '把中继的审计回答收成所有者记录。不是审计回答就没有'
    if 正文=='':
        return None
    try:
        解析=json.loads(正文)
    except ValueError:
        return None
    if not 是记录(解析) or not isinstance(解析.get('events'),list):
        return None
    事件=[]
    for 事件项 in 解析['events']:
        if not 是记录(事件项) or not isinstance(事件项.get('id'),str) or not isinstance(事件项.get('action'),str) or not isinstance(事件项.get('createdAt'),str):
            return None
        if 'detail' in 事件项 and 事件项['detail'] is not None and not 是否json值(事件项['detail']):
            return None
        一行={'id':事件项['id'],'action':事件项['action'],'createdAt':事件项['createdAt']}
        if isinstance(事件项.get('actor'),str):
            一行['actor']=事件项['actor']
        if 'detail' in 事件项 and 事件项['detail'] is not None:
            一行['detail']=事件项['detail']
        事件.append(一行)
    return {'events':事件}
