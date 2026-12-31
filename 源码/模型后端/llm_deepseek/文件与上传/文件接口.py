'DeepSeek Files API 传输'
from __future__ import annotations
lazy from collections.abc import Callable as 可调用
lazy import re,time
lazy from dataclasses import dataclass as 数据类
lazy from urllib.parse import quote
lazy from ...llm import 语言模型错误
lazy from ...llm import 归属工具
lazy from ..异常 import 深求文件错误
lazy from .文件标识 import 文件标识工具
lazy from ..模型与定价.消息接口 import 消息接口工具,消息文件测试通道

__all__=[
    '文件连接','远程文件','文件分页','上传请求','错误详情',
    '最小文件过期秒','最大文件过期秒','最大文件上传字节','最大存储文件数','最大存储文件字节',
    '深求文件错误','深求文件客户端',
]

最小文件过期秒=3600
最大文件过期秒=2592000
最大文件上传字节=128*1024*1024
最大存储文件数=10000
最大存储文件字节=25*1024*1024*1024
配额详情=re.compile(
    r'(?:quota|storage|stored files|file count|too many files)',
    re.ASCII|re.IGNORECASE,
)

@数据类(frozen=True)
class 文件连接:
    'Files 客户端用的端点、密钥，以及密钥是否走账号令牌'
    基址:str
    密钥:object
    账号凭证:bool

@数据类(frozen=True)
class 远程文件:
    'Files API 返回的一个文件对象。时间字段是秒'
    标识:object
    字节数:int
    创建于:int
    文件名:str

@数据类(frozen=True)
class 文件分页:
    'Files 列表的一页。末标识缺席为 None'
    文件表:tuple
    还有更多:bool
    末标识:object

@数据类(frozen=True)
class 上传请求:
    '一次上传的字节、媒体类型、文件名与过期秒'
    数据:bytes
    媒体类型:str
    文件名:str
    过期秒:int

@数据类(frozen=True)
class 错误详情:
    'Files 错误信封解出的可读详情与原文消息'
    详情:str
    消息:object

class 深求文件客户端:
    '直接 Files 客户端，拒绝重定向以免凭证离开源'
    def __init__(自身,连接:文件连接,发请求函数:可调用):
        '记下端点、密钥快照与传输'
        自身.密钥=连接.密钥
        自身.账号凭证=连接.账号凭证
        自身.发请求=发请求函数
        自身.基址=消息接口工具.消息接口根(连接.基址)

    @staticmethod
    def 是否配额错误(错误:object)->bool:
        '上传失败是否报告存储或文件数配额'
        return isinstance(错误,深求文件错误) and 配额详情.search(错误.detail) is not None

    @staticmethod
    def 非法响应(操作:str)->语言模型错误:
        '畸形响应'
        return 语言模型错误('DeepSeek Files API 返回了非法的 '+操作+' 响应。','INVALID_RESPONSE')

    @staticmethod
    def 解析文件对象(原始对象:object,操作:str)->远程文件:
        '校验提供方文件元数据，转成进程内的远程文件'
        if not isinstance(原始对象,dict):
            raise 深求文件客户端.非法响应(操作)
        创建=原始对象['created_at'] if 'created_at' in 原始对象 else None
        if isinstance(创建,str):
            创建于=int(time.mktime(time.strptime(创建[:19],'%Y-%m-%dT%H:%M:%S'))) if 'T' in 创建 else int(time.time())
        else:
            创建于=float('nan')
        标识=原始对象['id'] if 'id' in 原始对象 else None
        种类=原始对象['type'] if 'type' in 原始对象 else None
        媒体类型=原始对象['mime_type'] if 'mime_type' in 原始对象 else None
        字节数=原始对象['size_bytes'] if 'size_bytes' in 原始对象 else None
        文件名=原始对象['filename'] if 'filename' in 原始对象 else None
        if (not isinstance(标识,str) or 标识==''
                or 种类!='file'
                or not isinstance(媒体类型,str)
                or not isinstance(字节数,int) or isinstance(字节数,bool) or 字节数<0
                or not isinstance(创建于,int) or 创建于<0
                or not isinstance(文件名,str) or 文件名==''):
            raise 深求文件客户端.非法响应(操作)
        return 远程文件(文件标识工具.深求文件标识(标识),字节数,创建于,文件名)

    @staticmethod
    def 提供方详情(响应体:object)->错误详情:
        '解析错误信封'
        if not isinstance(响应体,dict):
            return 错误详情('',None)
        错误=响应体['error'] if 'error' in 响应体 else None
        if not isinstance(错误,dict):
            return 错误详情('',None)
        消息=错误['message'] if ('message' in 错误 and isinstance(错误['message'],str)) else None
        详情段=[一段 for 一段 in (错误['code'] if 'code' in 错误 else None,
            错误['type'] if 'type' in 错误 else None,消息) if isinstance(一段,str)]
        return 错误详情(' '.join(详情段),消息)

    def 请求(自身,路径:str,方法:str,数据:dict|None=None,文件:dict|None=None)->object:
        '发请求'
        请求头映射=dict(归属工具.归属头())
        请求头映射['x-dsh-auth-token' if 自身.账号凭证 else 'x-api-key']=自身.密钥
        请求头映射['anthropic-version']='2023-06-01'
        请求头映射['anthropic-beta']=消息文件测试通道
        try:
            响应=自身.发请求(方法,自身.基址+路径,headers=请求头映射,data=数据,files=文件,allow_redirects=False,timeout=None)
        except Exception as 错误:
            raise 语言模型错误('DeepSeek Files API 请求失败','TRANSPORT',{'cause':错误})
        if 响应.status_code>=200 and 响应.status_code<300:
            return 响应
        解析=None
        try:
            解析=响应.json()
        except Exception:
            pass#响应体不是 JSON 时保留只有状态码的消息；解析失败不能顶替 HTTP 错误
        提取=自身.提供方详情(解析)
        raise 深求文件错误(
            提取.消息 or 'DeepSeek Files API 错误（HTTP '+str(响应.status_code)+'）',
            响应.status_code,提取.详情)

    def 上传(自身,输入:上传请求)->远程文件:
        '上传一张带显式过期的图'
        数据=输入.数据
        if len(数据)>最大文件上传字节:
            raise 语言模型错误('DeepSeek Files API 上传超过 128 MiB。','INVALID_REQUEST')
        过期=输入.过期秒
        if (not isinstance(过期,int)) or isinstance(过期,bool) or 过期<最小文件过期秒 or 过期>最大文件过期秒:
            raise 语言模型错误('DeepSeek 文件过期时间必须在 3600 到 2592000 秒之间。','INVALID_REQUEST')
        表单字段={'expires_after[anchor]':'created_at','expires_after[seconds]':str(过期)}
        文件={'file':(输入.文件名,bytes(数据),输入.媒体类型)}
        响应=自身.请求('/files','POST',数据=表单字段,文件=文件)
        try:
            响应正文=响应.json()
        except Exception as 错误:
            raise 语言模型错误('DeepSeek Files API 上传返回了非法 JSON（HTTP '+str(响应.status_code)+'）。','INVALID_RESPONSE',{'status':响应.status_code,'cause':错误})
        return 自身.解析文件对象(响应正文,'upload')

    def 列出(自身,之后:object,数量:int|None)->文件分页:
        '列一页提供方排序的文件'
        查询=[]
        if 之后 is not None:
            查询.append('after_id='+quote(str(之后)))
        if 数量 is not None:
            查询.append('limit='+str(数量))
        路径='/files'+('?'+'&'.join(查询) if len(查询)>0 else '')
        响应=自身.请求(路径,'GET')
        响应值=响应.json()
        if not isinstance(响应值,dict):
            raise 自身.非法响应('list')
        数据=响应值['data'] if 'data' in 响应值 else None
        还有更多=响应值['has_more'] if 'has_more' in 响应值 else None
        首标识=响应值['first_id'] if 'first_id' in 响应值 else None
        尾标识=响应值['last_id'] if 'last_id' in 响应值 else None
        if (not isinstance(数据,list) or not isinstance(还有更多,bool)
                or (首标识 is not None and not isinstance(首标识,str))
                or (尾标识 is not None and not isinstance(尾标识,str))):
            raise 自身.非法响应('list')
        文件表=tuple(自身.解析文件对象(文件项,'list') for 文件项 in 数据)
        return 文件分页(文件表,还有更多,None if 尾标识 is None else 文件标识工具.深求文件标识(尾标识))

    def 取回(自身,文件号:str)->远程文件:
        '取回一个文件对象'
        响应=自身.请求('/files/'+quote(文件号,safe=''),'GET')
        return 自身.解析文件对象(响应.json(),'retrieve')

    def 删除(自身,文件号:object):
        '删除一个提供方文件'
        响应=自身.请求('/files/'+quote(文件号,safe=''),'DELETE')
        响应值=响应.json()
        if not isinstance(响应值,dict) or 响应值.get('id')!=文件号 or 响应值.get('type')!='file_deleted':
            raise 自身.非法响应('delete')
