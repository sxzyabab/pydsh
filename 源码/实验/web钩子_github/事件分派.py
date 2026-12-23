'GitHub HTTP 鉴权、解析与即发即弃分发'
from __future__ import annotations
from collections.abc import Callable as 可调用
from typing import TYPE_CHECKING as 仅类型检查
import hashlib,hmac,json#签名与 JSON
if 仅类型检查:
    from ...依赖.cordis import 上下文
from ...基础设施.通用工具 import 当前毫秒
from ...工具.值 import 快照json值#无损 JSON 快照
from ..web钩子 import 网络钩子来源标识,网络钩子投递标识
from ..web钩子 import 网络钩子错误#运行时失败
from .异常 import 网络钩子http错误#不含请求数据的 HTTP 拒绝
from .正文 import 读取有界utf8正文

__all__=['创建GitHub网络钩子事件分派']

def 读取必填头(请求:object,头名:str)->str:
    """要求唯一、非空的请求头。
    请求为 webServer 对象，头名为小写
    """
    头表=请求.headers
    if 头名 not in 头表:
        raise 网络钩子http错误(400,f'缺少 {头名} 头')
    头字段值=头表[头名]
    if isinstance(头字段值,list):
        if len(头字段值)!=1:
            raise 网络钩子http错误(400,f'缺少 {头名} 头')
        头文本=头字段值[0]
    else:
        头文本=头字段值
    if 头文本 is None or str(头文本).strip()=='':
        raise 网络钩子http错误(400,f'缺少 {头名} 头')
    return str(头文本)

def 是否json内容类型(类型文本:object)->bool:
    'Content-Type 是否为 JSON，且最多带一个 UTF-8 charset'
    if 类型文本 is None:
        return False
    if isinstance(类型文本,list):
        if len(类型文本)==0:
            return False
        类型文本=类型文本[0]
    部分=[类型段.strip() for 类型段 in str(类型文本).split(';')]
    if len(部分)==0 or 部分[0].lower()!='application/json':
        return False
    if len(部分)==1:
        return True
    if len(部分)!=2:
        return False
    return 部分[1].lower() in ('charset=utf-8','charset="utf-8"')

def 发送响应(响应对象:object,状态码:int,消息:str|None=None):
    '恰好发送一次空响应或纯文本响应'
    if 消息 is None:
        响应对象.writeHead(状态码)
        响应对象.end()
        return
    响应对象.writeHead(状态码,{'content-type':'text/plain; charset=utf-8'})
    响应对象.end(消息)

def 解析载荷(正文:str)->object:
    '把正文解析为可无损快照的 JSON 对象'
    try:
        载荷对象=json.loads(正文)
    except json.JSONDecodeError:
        raise 网络钩子http错误(400,'请求体不是合法 JSON')
    if 载荷对象 is None or not isinstance(载荷对象,dict):
        raise 网络钩子http错误(400,'GitHub webhook 载荷必须是 JSON 对象')
    try:
        快照=快照json值(载荷对象)
    except ValueError:
        raise 网络钩子http错误(400,'GitHub webhook 载荷不是无损 JSON') from None
    return 快照

def 校验签名(密钥:str,正文:str,签名头:str)->bool:
    '校验 GitHub HMAC-SHA256 签名头（sha256=…）'
    if not 签名头.startswith('sha256='):
        return False
    期望=签名头[7:]
    实际=hmac.new(密钥.encode('utf-8'),正文.encode('utf-8'),hashlib.sha256).hexdigest()
    return hmac.compare_digest(期望,实际)

def 创建GitHub网络钩子事件分派(上下文:上下文,配置:dict)->可调用:
    """创建一条精确路由的 GitHub 事件分派入口。
    配置为 dict
    """
    def 分派入口(请求:object,响应对象:object):
        '鉴权并解析后立即分发；不等待规则结算'
        #只收 POST 的 JSON，签名和投递头必须在
        try:
            方法=请求.method
            if 方法!='POST':
                响应对象.setHeader('allow','POST')
                raise 网络钩子http错误(405,'不允许该方法')
            头表=请求.headers
            内容类型=头表['content-type'] if 'content-type' in 头表 else None
            if not 是否json内容类型(内容类型):
                raise 网络钩子http错误(415,'内容类型必须是 application/json')
            正文=读取有界utf8正文(请求,配置['maxBodyBytes'])
            签名=读取必填头(请求,'x-hub-signature-256')
            投递号=读取必填头(请求,'x-github-delivery')
            事件名=读取必填头(请求,'x-github-event')
            凭据=上下文.credentials.解析(配置['secretEnv'])
            if 凭据 is None or 凭据.解析值=='':
                raise 网络钩子http错误(503,'GitHub webhook 密钥不可用')
            if not 校验签名(凭据.解析值,正文,签名):
                raise 网络钩子http错误(401,'webhook 签名无效')
            #签名过了才解析载荷，分发不等规则返回
            载荷=解析载荷(正文)
            投递={
                'kind':'github',
                'source':网络钩子来源标识(配置['source']),
                'deliveryId':网络钩子投递标识(投递号),
                'event':{'name':事件名,'payload':载荷},
                'receivedAt':当前毫秒(),#纪元毫秒
            }
            try:
                上下文.webhookRuntime.dispatch(投递)#即发即弃，不等规则返回
            except 网络钩子错误:
                上下文.日志.警告('webhook-github: dispatch unavailable')
                raise 网络钩子http错误(503,'webhook 运行时不可用')
            发送响应(响应对象,202)
        except 网络钩子http错误 as 错误:
            消息=错误.args[0] if len(错误.args)>0 else None#可回写的安全消息
            发送响应(响应对象,错误.状态码,消息)
        except (TypeError,OSError,UnicodeDecodeError):
            上下文.日志.警告('webhook-github: request failed')
            发送响应(响应对象,503,'webhook 入口不可用')
    return 分派入口
