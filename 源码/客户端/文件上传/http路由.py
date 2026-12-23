'已认证原始字节上传路由。校验之后一律回 200 的 JSON'
from __future__ import annotations
from collections.abc import Callable as 可调用
from typing import TYPE_CHECKING as 仅类型检查
from urllib.parse import parse_qs as 解析查询,urlsplit as 解析网址
from ...基础设施.通用工具 import 紧凑json编码
from ...宿主.web服务器 import 桥接响应
from ...工具.标识构造 import 标识构造
from .协议 import 文件上传路径
if 仅类型检查:
    from ...依赖.cordis import 上下文
    from . import 文件上传服务

__all__=['登记上传路由','处理文件上传http']

回应头={'content-type':'application/json; charset=utf-8','cache-control':'no-store'}
分片字节=65536#一次从 Flask 请求流读出的字节数，块大小只影响内存峰值
本机地址=('::1','[::1]')


def 是否本机(请求:object)->bool:
    '''这次请求是不是从本机回环地址发起的。

    这是准入的占位实现。上游这条路由挂在已认证的 Connection 上，
    本仓没有认证层可复用，远程连接只向 webserver/authorize 提问而不提供它，
    全库也没有该事件的提供方。所以在认证层落地之前只放行本机回环，
    其余一律拒绝。换真准入时只替换本函数，路由与处理函数不动。'''
    地址=请求._瓶.remote_addr
    if not isinstance(地址,str):
        return False
    return 地址 in 本机地址 or 地址.startswith('127.')


def 失败应答(码:str,说明:str,状态:int=200)->桥接响应:
    '一条失败结果。状态 200 表示请求本身通过校验、失败在业务侧'
    return 桥接响应(
        紧凑json编码({'ok':False,'error':{'code':码,'message':说明,'details':{}}}),
        状态,
        回应头,
    )


def 正文分片(请求:object):
    '按顺序交出请求体块，不把整包拼在内存里。正文为空时一块都不交'
    流=请求._瓶.stream
    while True:
        块=流.read(分片字节)
        if not 块:
            return
        yield 块


def 读查询(请求:object,键:str)->str:
    '查询里的第一个值。没有就是空串'
    参数=解析查询(解析网址(请求.url).query,keep_blank_values=True)
    值=参数.get(键) or []
    return 值[0] if len(值)>0 else ''


def 内容媒体类型(请求:object)->str:
    '去掉参数后的小写媒体类型'
    原文=请求.headers.get('content-type') or ''
    return 原文.split(';',1)[0].strip().lower()


def 处理文件上传http(服务:文件上传服务,请求:object)->桥接响应:
    '''处理一次原始字节上传。

    上游还接受 mediaType 查询参数把正文当提示图像暂存，本仓附件后端没有
    uploadImageStream 的对应能力，所以这里只按原字节文件暂存，不看该参数。
    图像暂存要等附件后端补齐再做，不在本轮伪造。'''
    if 请求.method!='POST':
        return 桥接响应(None,405,{'allow':'POST'})
    if 是否本机(请求) is not True:
        return 桥接响应('在认证落地之前，这条上传路由只接受本机访问',403,{})
    if 内容媒体类型(请求)!='application/octet-stream':
        return 桥接响应('内容类型必须是 application/octet-stream',415,{})
    会话标识=读查询(请求,'sessionId')
    if 会话标识=='':
        return 桥接响应('必须提供 sessionId',400,{})
    显示名=读查询(请求,'name')
    上传参数={'sessionId':标识构造(会话标识),'data':正文分片(请求)}
    if 显示名!='':
        上传参数['name']=显示名
    try:
        值=服务.流式上传(上传参数)
    except Exception as 错误:
        码=getattr(错误,'code',None)
        return 失败应答(码 if isinstance(码,str) else 'gateway/internal',str(错误))
    return 桥接响应(紧凑json编码({'ok':True,'value':值}),200,回应头)


def 登记上传路由(上下文:上下文,服务:文件上传服务)->可调用:
    '把上传路由挂到网页服务上。返回拆除器，随登记它的纤程一起卸'
    def 处理(请求:object)->桥接响应:
        '把这次请求交给文件上传服务'
        return 处理文件上传http(服务,请求)
    return 上下文.webServer.登记路由({
        'kind':'exact',
        'path':文件上传路径,
        'fetch':处理,
        'methods':['POST'],
    })
