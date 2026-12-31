'''发往 DeepSeek 语音识别接口的一次请求，以及它结果的分类。
诊断带状态与服务端消息，不含凭据与录音正文。'''
from __future__ import annotations
lazy import json
lazy from dataclasses import dataclass as 数据类
lazy from http import client as 超文本
lazy from urllib.parse import urlsplit as 拆分地址
lazy from ...基础设施.通用工具 import 当前毫秒
lazy from .异常 import (
    语音转写深求错误,
    深求可重试,
    深求额度用尽,
    深求服务不可用,
    深求音频无效,
)

__all__=[
    '识别调用','识别文本','凭证被拒','请求失败','读取结果',
    '状态码失败表','消息保留码元数','读取块字节数','传输异常类型',
    '深求转写请求工具',
]

状态码失败表=frozendict({
    400:深求音频无效,#录音不合服务端要求
    402:深求额度用尽,#余额或额度不足
    404:深求服务不可用,#端点不存在，部署地址指错了服务
    408:深求可重试,#服务端等待超时
    413:深求音频无效,#录音超出服务端上限
    429:深求可重试,#限流
    503:深求可重试,#服务过载，按限流稍后重试
    504:深求可重试,#网关超时
})

消息保留码元数=200#服务端消息只在诊断里露一小段

读取块字节数=8192#正文按块读才能封顶，块大小只影响往返次数

传输异常类型=(OSError,超文本.HTTPException)#连接、读取与协议错误的共同上界

@数据类
class 识别调用:
    '一次识别的请求事实；凭据来自已解析的授权'
    端点:str
    请求头:dict
    正文:bytes
    内容类型:str
    超时毫秒:int
    响应上限字节:int

@数据类
class 识别文本:
    '服务端认出了文字；时长缺席时调用方用上传前的录音时长'
    文本:str
    时长毫秒:int|float|None

@数据类
class 凭证被拒:
    '服务端以 401 拒绝了本次凭据'
    诊断:str

@数据类
class 请求失败:
    '服务端以其余状态拒绝了本次请求'
    失败类:type
    诊断:str

@数据类
class 读取结果:
    '有界读出的正文，以及它是被体积上限还是被期限截住的'
    正文:str
    超限:bool
    超时:bool

class 深求转写请求工具:
    'DeepSeek 语音识别 HTTP 请求与结果分类'
    @staticmethod
    def 打开识别(调用:识别调用)->识别文本 |凭证被拒 |请求失败:
        '''发出请求并按状态与正文分类；四种结果各自成类，调用方按类型分派。
        3xx 不跟随：接口没有重定向语义，跟过去只会把录音发给不知道的地方。'''
        #超时既是连接与单次读取的上限，期限则从发请求前算起，覆盖读完正文
        拆开=拆分地址(调用.端点)
        超时秒=调用.超时毫秒/1000.0
        if 拆开.scheme=='https':
            连接=超文本.HTTPSConnection(拆开.hostname,拆开.port,timeout=超时秒)
        else:
            连接=超文本.HTTPConnection(拆开.hostname,拆开.port,timeout=超时秒)
        路径=拆开.path if len(拆开.path)>0 else '/'
        if len(拆开.query)>0:
            路径=路径+'?'+拆开.query
        请求头=dict(调用.请求头)
        请求头['content-type']=调用.内容类型
        截止毫秒=当前毫秒()+调用.超时毫秒
        try:
            连接.request('POST',路径,body=调用.正文,headers=请求头)
            响应=连接.getresponse()
        except TimeoutError as 错误:
            连接.close()
            return 请求失败(
                失败类=深求可重试,
                诊断='云端转写在 '+str(调用.超时毫秒)+' 毫秒内没有响应：'+深求转写请求工具.描述传输错误(错误),
            )
        except 传输异常类型 as 错误:
            连接.close()
            return 请求失败(失败类=深求服务不可用,诊断='请求失败：'+深求转写请求工具.描述传输错误(错误))
        状态码=响应.status
        #3xx 与 401 只看状态；401 不读正文，免得被拒后还传完一整段录音
        if 300<=状态码<400:
            响应.close()
            连接.close()
            return 请求失败(失败类=深求服务不可用,诊断='HTTP '+str(状态码)+' 重定向被拒')
        if 状态码==401:
            响应.close()
            连接.close()
            return 凭证被拒(诊断='HTTP 401')
        #其余状态先有界读正文，再按状态码与正文分类
        try:
            读出=深求转写请求工具.读取正文(响应,调用.响应上限字节,截止毫秒)
        except TimeoutError as 错误:
            return 请求失败(
                失败类=深求可重试,
                诊断='云端转写在 '+str(调用.超时毫秒)+' 毫秒内没有读完响应：'+深求转写请求工具.描述传输错误(错误),
            )
        except 传输异常类型 as 错误:
            return 请求失败(失败类=深求服务不可用,诊断='读取响应失败：'+深求转写请求工具.描述传输错误(错误))
        finally:
            响应.close()
            连接.close()
        if 读出.超时:
            return 请求失败(
                失败类=深求可重试,
                诊断='云端转写在 '+str(调用.超时毫秒)+' 毫秒内没有读完响应',
            )
        if 读出.超限:
            return 请求失败(
                失败类=语音转写深求错误,
                诊断='响应超过了 '+str(调用.响应上限字节)+' 字节的上限',
            )
        return 深求转写请求工具.分类结果(状态码,读出.正文)

    @staticmethod
    def 读取正文(响应:object,上限:int,截止毫秒:int)->读取结果:
        '有界读取响应正文；超过上限或过了期限立刻停下，由调用方报成一次失败'
        片列表=[]
        合计=0
        while True:
            #期限查在每次读之前，已经读完的整段正文不会因为读完时刚好过点而被丢弃
            if 当前毫秒()>截止毫秒:
                return 读取结果(正文='',超限=False,超时=True)
            片=响应.read(读取块字节数)
            if len(片)==0:
                全部=b''.join(片列表)
                return 读取结果(正文=全部.decode('utf-8','replace'),超限=False,超时=False)
            合计=合计+len(片)
            if 合计>上限:
                return 读取结果(正文='',超限=True,超时=False)
            片列表.append(片)

    @staticmethod
    def 分类结果(状态码:int,正文原始:str)->识别文本 |请求失败:
        '按状态码与 JSON 正文分类；网关页、截断正文与不合形状的正文都不算服务端答复'
        try:
            载荷=json.loads(正文原始)
        except ValueError:#非 JSON：网关页或截断正文，内容不进诊断
            载荷=None
        if 状态码==200:
            文本=载荷.get('text') if isinstance(载荷,dict) else None
            if not isinstance(文本,str):
                return 请求失败(失败类=语音转写深求错误,诊断='识别结果不是服务端约定的形状')
            时长=载荷.get('duration_ms')
            if isinstance(时长,bool) or not isinstance(时长,(int,float)):
                时长=None
            return 识别文本(文本=文本,时长毫秒=时长)
        详情=深求转写请求工具.读取服务消息(载荷)
        诊断='HTTP '+str(状态码)
        if 详情 is not None:
            诊断=诊断+': '+详情
        if 状态码 in 状态码失败表:
            return 请求失败(失败类=状态码失败表[状态码],诊断=诊断)
        return 请求失败(失败类=语音转写深求错误,诊断=诊断)

    @staticmethod
    def 读取服务消息(载荷:object)->str|None:
        '取出 error.message 并截到保留码元数；形状不对就答不出消息'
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
