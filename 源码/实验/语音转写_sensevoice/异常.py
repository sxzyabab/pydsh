from __future__ import annotations
import errno,re
from ...工具.超时 import 超时原因

__all__=['分类下载失败','语音下载错误','语音下载停住','语音输入错误']

码表=(
    ('dns',re.compile(r'^(ENOTFOUND|EAI_AGAIN)$')),
    ('timeout',re.compile(r'^(ETIMEDOUT|ERR_SOCKET_CONNECTION_TIMEOUT|UND_ERR_(CONNECT|HEADERS|BODY)_TIMEOUT)$')),
    ('certificate',re.compile(r'^(CERT_[A-Z_]+|ERR_TLS_CERT_ALTNAME_INVALID|DEPTH_ZERO_SELF_SIGNED_CERT|SELF_SIGNED_CERT_IN_CHAIN|UNABLE_TO_VERIFY_LEAF_SIGNATURE|UNABLE_TO_GET_ISSUER_CERT_LOCALLY)$')),
    ('storage',re.compile(r'^(ENOSPC|EDQUOT|EACCES|EPERM|EROFS)$')),
    ('network',re.compile(r'^(ECONNREFUSED|ECONNRESET|ENETUNREACH|EHOSTUNREACH|EPIPE|UND_ERR_SOCKET)$')),
)

def 分类下载失败(失败:object)->dict:
    '检查网络与文件系统原因，不公开其消息'
    待办=[失败]
    访过的错误=set()
    原因='unknown'
    while 待办:
        错误=待办.pop(0)
        if not isinstance(错误,Exception) or 错误 in 访过的错误:
            continue
        访过的错误.add(错误)
        if isinstance(错误,超时原因) or isinstance(错误,TimeoutError):
            return {'reason':'timeout'}
        if isinstance(错误,OSError) and isinstance(错误.errno,int):
            错误码=errno.errorcode.get(错误.errno)
        elif 'code' in 错误.__dict__:
            错误码=错误.code
        else:
            错误码=None
        if isinstance(错误码,str):
            for 失败种类,模式 in 码表:
                if 模式.match(错误码):
                    return {'reason':失败种类,'code':错误码}
        if isinstance(错误,TypeError) and str(错误)=='fetch failed':
            原因='network'
        上游原因=getattr(错误,'__cause__',None)
        if 上游原因 is not None:
            待办.append(上游原因)
        if isinstance(错误,ExceptionGroup):
            待办.extend(错误.exceptions)
    return {'reason':原因}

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
