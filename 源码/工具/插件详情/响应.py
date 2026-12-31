'宿主路由返回详情文档旁图片的 HTTP 响应'
from __future__ import annotations
lazy from typing import TypedDict

__all__=[
    '详情图片数据','详情图片响应',
]

失败状态=frozendict({
    'too-large':413,
    'network':502,
    'denied':403,
    'git-unavailable':503,
    'invalid':400,
})
#直接打开的 SVG 不能在已认证的 API 源上跑脚本
安全策略="sandbox; default-src 'none'; style-src 'unsafe-inline'"

class 详情图片数据(TypedDict):
    '详情文档旁读到的一张图片'
    bytes:bytes
    mediaType:str

def 详情图片响应(结果:dict|str|None,缓存控制:str)->dict:
    """图片路由的响应：有图片时带缓存控制；没有图片时 404；失败时用该失败的状态，正文是失败种类。
    每个响应都带 nosniff 和 sandbox 内容安全策略。只有图片带上缓存控制"""
    if isinstance(结果,dict):
        状态=200
        #成功时拷一份字节，避免响应绑住调用方的缓冲
        主体=bytes(结果['bytes'])
        类型=结果['mediaType']
    elif 结果 is None:
        状态=404
        主体='not found'
        类型=None
    else:
        状态=失败状态[结果]
        主体=结果
        类型=None
    return {
        'status':状态,
        'headers':{
            'Content-Type':类型 if 类型 is not None else 'text/plain; charset=utf-8',
            'Cache-Control':缓存控制 if 状态==200 else 'no-store',
            'X-Content-Type-Options':'nosniff',
            'Content-Security-Policy':安全策略,
        },
        'body':主体,
    }
