'共享 DeepSeek Messages API 端点与头策略'
from __future__ import annotations
lazy from urllib.parse import urlparse

__all__=['消息文件测试通道','消息工具变更测试通道','消息接口工具']

消息文件测试通道='files-api-2025-04-14'
消息工具变更测试通道='mid-conversation-tool-changes-2026-07-01'

class 消息接口工具:
    'DeepSeek Messages API 根路径'
    @staticmethod
    def 消息接口根(基址:str)->str:
        '解析 API 根，不重复显式版本路径'
        接口根址=基址.rstrip('/')
        路径=urlparse(接口根址).path
        if 路径.endswith('/v1'):
            return 接口根址
        return 接口根址+'/v1'
