'发往 DeepSeek 语音合成接口的请求，并按响应头分类。诊断带状态与服务端消息，不含凭据与朗读文本；请求原始 PCM 并关闭 Markdown 过滤'
from __future__ import annotations
lazy import json
lazy from dataclasses import dataclass as 数据类
lazy from http import client as 超文本
lazy from urllib.parse import urlsplit as 拆分地址
lazy from .异常 import (
    文本转语音深求错误,
    深求文本被拒,
    深求额度用尽,
    深求服务不可用,
    深求可重试,
)

__all__=[
    '合成调用','音频流','凭证被拒','请求失败',
    '状态码失败表','错误正文上限字节','消息保留码元数','传输错误',
    '深求合成请求工具',
]

状态码失败表=frozendict({
    400:深求文本被拒,#文本不合服务端要求
    402:深求额度用尽,#余额或额度不足
    404:深求服务不可用,#端点不存在
    408:深求可重试,#服务端等待超时
    413:深求文本被拒,#文本超出服务端上限
    429:深求可重试,#限流
    503:深求可重试,#服务过载，按限流稍后重试
    504:深求可重试,#网关超时
})

错误正文上限字节=16*1024#超过这个量级的错误正文只报状态码，免得把网关页整个读进来

消息保留码元数=200#服务端消息只在诊断里露一小段

传输错误=(OSError,超文本.HTTPException)#连接、读取与协议错误的共同上界

@数据类
class 合成调用:
    '一次合成的请求事实；凭据来自已解析的授权'
    端点:str
    请求头:dict
    文本:str
    语音:str
    空闲超时毫秒:int

@数据类
class 音频流:
    '响应头已判为音频：正文与连接都要在读完时关掉'
    响应:object
    连接:object

@数据类
class 凭证被拒:
    '服务端以 401 拒绝了本次凭据'
    诊断:str

@数据类
class 请求失败:
    '服务端以其余状态拒绝了本次请求'
    失败类:type
    诊断:str

class 深求合成请求工具:
    'DeepSeek 语音合成 HTTP 请求与响应分类'
    @staticmethod
    def 打开合成(调用:合成调用)->音频流|凭证被拒|请求失败:
        '发出请求并按响应头分类；三种结果各自成类，调用方按类型分派'
        #按端点建连接并 POST JSON
        拆开=拆分地址(调用.端点)
        超时秒=调用.空闲超时毫秒/1000.0
        if 拆开.scheme=='https':
            连接=超文本.HTTPSConnection(拆开.hostname,拆开.port,timeout=超时秒)
        else:
            连接=超文本.HTTPConnection(拆开.hostname,拆开.port,timeout=超时秒)
        路径=拆开.path if len(拆开.path)>0 else '/'
        if len(拆开.query)>0:
            路径=路径+'?'+拆开.query
        请求头=dict(调用.请求头)
        请求头['content-type']='application/json'
        正文=json.dumps(
            {'text':调用.文本,'voice_id':调用.语音,'format':'pcm','filter_markdown':False},
            ensure_ascii=False,
            separators=(',',':'),
            allow_nan=False,
        ).encode('utf-8')
        try:
            连接.request('POST',路径,body=正文,headers=请求头)
            响应=连接.getresponse()
        except 传输错误:
            连接.close()
            raise
        #3xx 直接拒绝；401 收成凭证被拒
        if 300<=响应.status<400:
            响应.close()
            连接.close()
            raise OSError('语音合成端点拒绝了重定向')
        if 响应.status==401:
            响应.close()
            连接.close()
            return 凭证被拒(诊断='HTTP 401')
        #200 且非 JSON 才是音频，其余按状态码表收成请求失败
        内容类型=响应.getheader('content-type')
        是json=内容类型 is not None and 内容类型.startswith('application/json')
        if 响应.status==200 and not 是json:
            return 音频流(响应=响应,连接=连接)
        详情=深求合成请求工具.读取服务消息(响应)
        状态码=响应.status
        响应.close()
        连接.close()
        诊断='HTTP '+str(状态码)
        if 详情 is not None:
            诊断=诊断+': '+详情
        if 状态码 in 状态码失败表:
            return 请求失败(失败类=状态码失败表[状态码],诊断=诊断)
        return 请求失败(失败类=文本转语音深求错误,诊断=诊断)

    @staticmethod
    def 读取服务消息(响应:object)->str|None:
        '有界读取服务端错误消息；网关页、超大正文与非法 JSON 都答不出消息'
        片段列表=[]
        已读字节=0
        while True:
            读出块=响应.read(8192)
            if len(读出块)==0:
                break
            已读字节=已读字节+len(读出块)
            if 已读字节>错误正文上限字节:
                return None
            片段列表.append(读出块)
        try:
            载荷=json.loads(b''.join(片段列表).decode('utf-8'))
        except (UnicodeError,ValueError):
            return None
        if not isinstance(载荷,dict):
            return None
        错误字段=载荷.get('error')
        if not isinstance(错误字段,dict):
            return None
        消息文本=错误字段.get('message')
        if not isinstance(消息文本,str):
            return None
        编码=消息文本.encode('utf-16-le')
        if len(编码)>消息保留码元数*2:
            return 编码[:消息保留码元数*2].decode('utf-16-le','ignore')
        return 消息文本

    @staticmethod
    def 描述传输错误(错误:object)->str:
        '把传输失败连同它的成因写成一行；外层包装消息常常本身没有信息'
        if not isinstance(错误,Exception):
            return str(错误)
        成因=错误.__cause__
        if isinstance(成因,Exception):
            return str(错误)+'（'+str(成因)+'）'
        return str(错误)
