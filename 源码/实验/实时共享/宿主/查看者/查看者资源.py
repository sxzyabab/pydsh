'查看页要的 index、壳资源和客户端包。字节都从所有者自己的页面服务读'
from __future__ import annotations
lazy from typing import TYPE_CHECKING as 仅类型检查
lazy import base64
if 仅类型检查:
    from ....依赖.cordis import 上下文
lazy from urllib.parse import urljoin
__all__=['读查看者资源']

资源源='http://viewer.invalid/'

def 不可用()->dict:
    '页面服务不在'
    return {'status':503,'body':{'error':'viewer-page-unavailable'}}

def 资源回答(内容类型:str,正文:object)->dict:
    '正文用普通 base64，好在每一跳上保持 JSON'
    if isinstance(正文,str):
        正文=正文.encode('utf-8')
    return {'status':200,'body':{'contentType':内容类型,'base64':base64.b64encode(bytes(正文)).decode('ascii')}}

def 读查看者资源(上下文:上下文,路径:str,对等:object)->dict:
    'plugins/ 走客户端模块表，其余走网页服务器的资源读取'
    #plugins/ 走客户端模块表
    目标=urljoin(资源源,路径)
    if 路径.startswith('plugins/'):
        模块=上下文.get('clientModules')
        if 模块 is None:
            return 不可用()
        请求=type('请求',(),{})()
        请求.method='GET'
        请求.url=目标
        响应=模块.fetchBundle(请求)
        if 响应['status']<200 or 响应['status']>=300:
            return {'status':响应['status'],'body':{'error':'asset-not-found'}}
        响应头=响应.get('headers') or {}
        类型=响应头.get('content-type') if isinstance(响应头,dict) else None
        if 类型 is None:
            类型='text/javascript; charset=utf-8'
        return 资源回答(类型,响应.get('body') or b'')

    #其余走网页服务器
    网页=上下文.get('webServer')
    if 网页 is None:
        return 不可用()
    请求=type('请求',(),{})()
    请求.method='GET'
    请求.url=目标
    响应=网页.readResource(请求,对等)
    if not 响应.ok:
        return {'status':响应.status,'body':{'error':'asset-not-found'}}
    类型=响应.headers.get('content-type')
    if 类型 is None:
        类型='application/octet-stream'
    正文=响应.body
    if isinstance(正文,list):
        片段列表=[]
        for 片段 in 正文:
            if isinstance(片段,str):
                片段=片段.encode('utf-8')
            片段列表.append(bytes(片段))
        正文=b''.join(片段列表)
    return 资源回答(类型,正文)
