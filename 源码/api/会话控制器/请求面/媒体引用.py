'经已组合文件系统 provider，对已认证的 GET/HEAD /api/file 读出有界文件响应'
from __future__ import annotations
lazy from typing import TYPE_CHECKING as 仅类型检查
lazy import mimetypes
lazy import os
lazy from urllib.parse import parse_qs as 解析查询串,urlparse as 解析网址
lazy from ....文件系统.文件系统 import 文件系统错误,失败码表
if 仅类型检查:
    from ....依赖.cordis import 上下文
    from ....文件系统.文件系统 import 文件系统

__all__=['媒体引用工具','会话媒体引用插件']

class 媒体引用工具:
    '有界文件媒体响应的构造与文件系统错误状态映射'
    基础响应头={
        'Cache-Control':'private, no-store',#禁止共享缓存
        'X-Content-Type-Options':'nosniff',#禁止嗅探
        # HTML/SVG 可能直接在已认证 API 源打开。
        'Content-Security-Policy':"sandbox; default-src 'none'",
    }

    #文件系统错误码到 HTTP 状态
    错误状态表={
        'FS_NOT_FOUND':404,
        'FS_NOT_REGULAR_FILE':403,
        'FS_PERMISSION_DENIED':403,
        'FS_SANDBOX_DENIED':403,
        'FS_TOO_LARGE':413,
        'FS_ABORTED':499,
    }

    @staticmethod
    def 失败响应(请求:dict,状态:int,文本:str)->dict:
        '失败响应；HEAD 无体'
        方法=请求['method'] if 'method' in 请求 else 'GET'
        正文=None if 方法=='HEAD' else 文本.encode('utf-8')
        return {'status':状态,'headers':dict(媒体引用工具.基础响应头),'body':正文}

    @staticmethod
    def 提供文件(请求:dict,文件系统:文件系统,最大字节:int)->dict:
        '解析 path、读元数据或有界字节并回响应。请求为 dict'
        网址=请求['url'] if 'url' in 请求 else ''
        参数=解析查询串(解析网址(网址).query)
        路径列表=参数['path'] if 'path' in 参数 else []
        路径=路径列表[0] if len(路径列表)>0 else None
        #缺 path、含空字节或不是绝对路径则 400
        if 路径 is None or 路径=='':
            return 媒体引用工具.失败响应(请求,400,'missing path')
        if '\0' in 路径 or not os.path.isabs(路径):
            return 媒体引用工具.失败响应(请求,400,'absolute path required')
        方法=请求['method'] if 'method' in 请求 else 'GET'
        try:
            目标=文件系统.解析(路径)
            媒体类型=mimetypes.guess_type(目标.展示路径)[0] or 'application/octet-stream'
            头=dict(媒体引用工具.基础响应头)
            头['Content-Type']=媒体类型
            #HEAD 只回报元数据。超限 413，非普通文件 403
            if 方法=='HEAD':
                信息=文件系统.状态(目标)
                if 信息 is None:
                    return 媒体引用工具.失败响应(请求,404,'not found')
                if 信息.类型!='file':
                    return 媒体引用工具.失败响应(请求,403,'not a regular file')
                if 信息.大小 is not None:
                    if 信息.大小>最大字节:
                        return 媒体引用工具.失败响应(请求,413,'文件超过字节上限')
                    头['Content-Length']=str(信息.大小)
                return {'status':200,'headers':头,'body':None}
            字节=文件系统.读取字节(目标,最大字节)
            字节=bytes(字节)#切片拷贝
            头['Content-Length']=str(len(字节))
            return {'status':200,'headers':头,'body':字节}
        except 文件系统错误 as 错误:
            #表外类型回 500。响应正文仍是稳定码字符串
            码=失败码表.取失败码(错误)
            状态=媒体引用工具.错误状态表[码] if 码 in 媒体引用工具.错误状态表 else 500
            return 媒体引用工具.失败响应(请求,状态,码)

class 会话媒体引用插件:
    '挂载已认证 GET|HEAD /api/file。连接服务负责认证；ctx.fs 提供执行世界的路径、读取与访问策略'
    依赖=['webServer','fs','attachments']

    def __init__(自身,上下文:上下文,配置值:object=None):
        '记下上下文与原始配置'
        自身.上下文=上下文
        自身.配置值=配置值

    def 初始化(自身):
        '启动时登记 GET|HEAD /api/file'
        上下文=自身.上下文
        最大字节=上下文.attachments.imageLimits['maxImageBytes']#沿用图片字节上限
        def 登记()->object:
            '登记 fetch 路由'
            def 处理(请求:dict)->dict:
                '转交媒体引用工具'
                return 媒体引用工具.提供文件(请求,上下文.fs,最大字节)
            return 上下文.webServer.登记获取({
                'path':'/api/file',
                'methods':['GET','HEAD'],
                'requestBody':'buffered',#缓冲请求体
                'fetch':处理,
            })
        上下文.副作用(登记,'session-controller: /api/file')
