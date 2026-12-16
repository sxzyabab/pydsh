'ctx.web 的 HTTP(S) 检索：校验 URL，用 requests 发 GET，限制时间、跳数和体积，分类文本，呈现交给 tool-web'
from dataclasses import dataclass as 数据类
import threading
import requests
from ..web import 网络错误,抓取超时,重定向被拒,提供方失败,内容类型不支持,响应过大
from .策略 import (
    校验抓取网址,
    分类内容类型,
)

线程=threading.Thread
会话类=requests.Session
超时异常=requests.Timeout
重定向过多=requests.TooManyRedirects
请求异常=requests.RequestException
本地抓取提供方标识='http'

@数据类
class 抓取正文:
    '按内容类型分过类的正文。交给工具层时按 kind、content 组回'
    种类:str
    内容:str

    def 组字典(自身):
        '工具层按 kind、content 读'
        return {'kind':自身.种类,'content':自身.内容}

@数据类
class 有界正文:
    '流读停在字节上限时的正文和截断标记'
    字节:bytes
    按字节截断:bool

class HTTP抓取提供方:
    '匿名的公开 HTTP(S) 抓取提供方'
    def __init__(自身,上限):
        '收下已解析上限（插件的 schemastery Config 提供默认值）'
        自身.上限=上限
        自身.id=本地抓取提供方标识

    def 可用(自身):
        '无需检查凭证——匿名公开抓取器始终可用'
        return True

    def 抓取(自身,请求,信号=None):
        '超时和跳数交给 requests，失败再收成网络错误'
        校验后网址=校验抓取网址(请求['url'],自身.上限['maxUrlLength'])
        会话=会话类()
        会话.max_redirects=自身.上限['maxRedirects']
        响应=None
        try:
            #requests 自己跟随重定向；timeout 用秒，正文按块读才能封顶
            响应=会话.get(
                校验后网址.geturl(),
                headers={
                    'user-agent':自身.上限['userAgent'],
                    'accept':'text/html,application/xhtml+xml,text/*;q=0.9,application/json;q=0.8',
                },
                timeout=自身.上限['timeoutMs']/1000,
                stream=True,
            )
            return 自身.读取正文(响应,信号)
        except 网络错误:
            raise
        #超时、跳数用尽和传输失败在响应回来前收口
        except 超时异常 as 错误:
            raise 抓取超时('网页抓取超时',错误)
        except 重定向过多 as 错误:
            raise 重定向被拒('exceeded the maximum of '+str(自身.上限['maxRedirects'])+' redirects',错误)
        except 请求异常 as 错误:
            raise 提供方失败(f'网页抓取失败: {错误}',错误)
        finally:
            if 响应 is not None:
                响应.close()
            会话.close()

    def 读取正文(自身,响应,信号):
        '不支持的类型直接拒绝；解码用响应给出的编码'
        内容类型=响应.headers.get('content-type')
        种类=分类内容类型(内容类型)
        if 种类 is None:
            文案='unknown' if 内容类型 is None else 内容类型
            raise 内容类型不支持(f'不支持的内容类型 {文案!r}')
        有界=自身.有界读取(响应,信号)
        字节=有界.字节
        按字节截断=有界.按字节截断
        编码=响应.encoding if 响应.encoding is not None else 'utf-8'
        try:
            解码文=字节.decode(编码,'replace')
        except LookupError as 错误:
            raise 内容类型不支持(f'不支持的字符集 {编码!r}',错误)
        按字符截断=len(解码文)>自身.上限['maxBodyChars']
        内容=解码文[:自身.上限['maxBodyChars']] if 按字符截断 else 解码文
        return {
            'url':响应.url,
            'statusCode':响应.status_code,
            'body':抓取正文(种类,内容).组字典(),
            'truncated':按字节截断 or 按字符截断,
        }

    def 有界读取(自身,响应,信号):
        '声明长度超上限就拒绝；流读超了只截断，丢掉的字节才算截断'
        声明=响应.headers.get('content-length')
        if 声明 is not None:
            try:
                长度=int(声明)
            except ValueError:
                长度=None#声明不是整数就当没有
            if 长度 is not None and 长度>自身.上限['maxResponseBytes']:
                raise 响应过大(f'响应超过了 {自身.上限["maxResponseBytes"]} 字节的上限')
        块列表=[]
        合计=0
        按字节截断=False
        for 块 in 响应.iter_content(65536):
            if 块 is None or len(块)==0:
                continue
            剩余=自身.上限['maxResponseBytes']-合计
            if len(块)>剩余:
                if 剩余>0:
                    块列表.append(块[:剩余])
                按字节截断=True
                break
            块列表.append(块)
            合计=合计+len(块)
        return 有界正文(b''.join(块列表),按字节截断)
