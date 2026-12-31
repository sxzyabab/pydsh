'web 的 HTTP(S) 检索：校验 URL，用 requests 发 GET，限制时间、跳数和体积，分类文本'
from __future__ import annotations
lazy from typing import TYPE_CHECKING as 仅类型检查
lazy from requests import Session as 会话
lazy from requests import Timeout as 超时异常
lazy from requests import TooManyRedirects as 重定向过多
lazy from requests import RequestException as 请求异常
lazy from ..web import (
    网络错误,抓取超时,重定向被拒,提供方失败,内容类型不支持,响应过大,
    抓取正文,抓取结果,
)
lazy from .策略 import 校验抓取网址,分类内容类型
if 仅类型检查:
    from ..web import 抓取上限,抓取请求

本地抓取提供方标识='http'


class HTTP抓取提供方:
    '匿名的公开 HTTP(S) 抓取提供方'
    def __init__(自身,上限:抓取上限):
        '收下已校验的抓取上限'
        自身.上限=上限
        自身.标识=本地抓取提供方标识

    def 可用(自身)->bool:
        '无需检查凭证——匿名公开抓取器始终可用'
        return True

    def 抓取(自身,请求:抓取请求)->抓取结果:
        '超时和跳数交给 requests，失败再收成网络错误'
        校验后网址=校验抓取网址(请求.网址,自身.上限.最大网址长度)
        连接=会话()
        连接.max_redirects=自身.上限.最大重定向数
        响应=None
        try:
            #requests 自己跟随重定向；timeout 用秒，正文按块读才能封顶
            响应=连接.get(
                校验后网址.geturl(),
                headers={
                    'user-agent':自身.上限.用户代理,
                    'accept':'text/html,application/xhtml+xml,text/*;q=0.9,application/json;q=0.8',
                },
                timeout=自身.上限.超时毫秒/1000,
                stream=True,
            )
            return 自身.读取正文(响应)
        except 网络错误:
            raise
        except 超时异常 as 错误:
            raise 抓取超时('网页抓取超时',错误)
        except 重定向过多 as 错误:
            raise 重定向被拒(f'重定向超过了 {自身.上限.最大重定向数} 次',错误)
        except 请求异常 as 错误:
            raise 提供方失败(f'网页抓取失败：{错误}',错误)
        finally:
            if 响应 is not None:
                响应.close()
            连接.close()

    def 读取正文(自身,响应:object)->抓取结果:
        '不支持的类型直接拒绝；解码用响应给出的编码'
        内容类型=None
        if 'content-type' in 响应.headers:
            内容类型=响应.headers['content-type']
        种类=分类内容类型(内容类型)
        if 种类 is None:
            文案='unknown' if 内容类型 is None else 内容类型
            raise 内容类型不支持(f'不支持的内容类型 {文案!r}')
        字节,按字节截断=自身.有界读取(响应)
        编码名=响应.encoding if 响应.encoding is not None else 'utf-8'
        try:
            解码文=字节.decode(编码名,'replace')
        except LookupError as 错误:
            raise 内容类型不支持(f'不支持的字符集 {编码名!r}',错误)
        按字符截断=len(解码文)>自身.上限.最大正文字符数
        内容=解码文[:自身.上限.最大正文字符数] if 按字符截断 else 解码文
        return 抓取结果(
            响应.url,响应.status_code,抓取正文(种类,内容),
            按字节截断 or 按字符截断,
        )

    def 有界读取(自身,响应:object)->tuple:
        '声明长度超上限就拒绝；流读超了只截断'
        声明=None
        if 'content-length' in 响应.headers:
            声明=响应.headers['content-length']
        if 声明 is not None:
            try:
                长度=int(声明)
            except ValueError:
                长度=None
            if 长度 is not None and 长度>自身.上限.最大响应字节数:
                raise 响应过大(f'响应超过了 {自身.上限.最大响应字节数} 字节的上限')
        块列表=[]
        合计=0
        按字节截断=False
        for 块 in 响应.iter_content(65536):
            if 块 is None or len(块)==0:
                continue
            剩余=自身.上限.最大响应字节数-合计
            if len(块)>剩余:
                if 剩余>0:
                    块列表.append(块[:剩余])
                按字节截断=True
                break
            块列表.append(块)
            合计=合计+len(块)
        return b''.join(块列表),按字节截断
