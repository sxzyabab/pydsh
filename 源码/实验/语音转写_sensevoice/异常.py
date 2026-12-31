from __future__ import annotations

__all__=['语音下载错误','语音下载停住','语音输入错误']

class 语音下载错误(Exception):
    '公开细节不含原始原因、凭据、签名 URL 与本地路径'
    def __init__(自身,下载:dict,原因:Exception|None=None):
        '记下结构化下载失败'
        码段=' ('+下载['code']+')' if 下载.get('code') else ''
        状态=下载.get('status')
        状态段='' if 状态 is None else ' (HTTP '+str(状态)+')'
        super().__init__('无法从 '+下载['source']+' 准备 '+下载['resource']+'：'+下载['reason']+码段+状态段)
        自身.download=下载
        if 原因 is not None:
            自身.__cause__=原因

class 语音下载停住(语音下载错误):
    '磁盘、权限或分不清原因。换一个下载源也不会好'

class 语音输入错误(Exception):
    '原生推理前拒绝的请求；已加载工作者可复用'
