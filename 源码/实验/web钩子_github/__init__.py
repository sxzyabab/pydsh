'面向 provider 中立 webhook 运行时的已签名 GitHub HTTP 适配器'
from __future__ import annotations
lazy from typing import TYPE_CHECKING as 仅类型检查
lazy from pydantic import BaseModel,ConfigDict,Field,field_validator
lazy import hashlib,hmac,json#签名与 JSON
if 仅类型检查:
    from ...依赖.cordis import 上下文
lazy from ...凭据.凭据 import 凭证工具
lazy from ...基础设施.通用工具 import 当前毫秒
lazy from ...工具.值 import json值工具#无损 JSON 快照
lazy from ...工具.标识构造 import 标识构造工具
lazy from ..web钩子 import 网络钩子错误#运行时失败
lazy from .异常 import 网络钩子http错误#不含请求数据的 HTTP 拒绝
lazy from . import (
    事件分派,
    正文,
    类型,
    异常,
)

包名='@deepseek-ai/dsh-webhook-github'


class github钩子配置(BaseModel):
    '已签名 GitHub 端点的路由与来源。四项都必填，未知键拒绝'
    model_config=ConfigDict(extra='forbid',populate_by_name=True,frozen=True)
    source:str=Field(min_length=1,description='来源标识，去掉首尾空白后的非空字符串')
    path:str=Field(min_length=1,description='绝对路径，不能是根路径，不能带结尾斜杠、查询或片段')
    secretEnv:str=Field(min_length=1,description='保存签名密钥的凭据名')
    maxBodyBytes:int=Field(gt=0,description='请求正文的字节上限')

    @field_validator('source')
    @classmethod
    def 核对来源(类,待验:str)->str:
        '首尾空白会让人以为配的是另一个来源'
        if 待验.strip()!=待验:
            raise ValueError('source 不能带首尾空白')
        return 待验

    @field_validator('path')
    @classmethod
    def 核对路径(类,待验:str)->str:
        '路由按精确路径匹配，根路径与带查询的写法都登记不上'
        if not 待验.startswith('/') or 待验=='/' or 待验.endswith('/') or '?' in 待验 or '#' in 待验:
            raise ValueError('path 必须是绝对路径，不能是根路径，也不能带结尾斜杠、查询或片段')
        return 待验

class 请求头工具:
    'GitHub webhook 请求上的必填头'
    @staticmethod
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

class 响应工具:
    'GitHub webhook HTTP 响应'
    @staticmethod
    def 发送响应(响应对象:object,状态码:int,消息:str|None=None):
        '恰好发送一次空响应或纯文本响应'
        if 消息 is None:
            响应对象.writeHead(状态码)
            响应对象.end()
            return
        响应对象.writeHead(状态码,{'content-type':'text/plain; charset=utf-8'})
        响应对象.end(消息)

__all__=['包名','web钩子_github插件','github钩子配置']
class web钩子_github插件:
    '在依赖的 WebServer 上登记一条已签名 GitHub 端点'
    依赖=['webServer','webhookRuntime','credentials']
    Config=github钩子配置

    def __init__(自身,上下文:上下文,配置值:github钩子配置):
        '记下上下文与已校验的配置'
        自身.上下文=上下文
        自身.配置值=配置值

    def 初始化(自身):
        上下文=自身.上下文
        配置值=自身.配置值
        配置={
            'source':配置值.source,
            'secretEnv':凭证工具.凭证引用(配置值.secretEnv),
            'maxBodyBytes':配置值.maxBodyBytes,
        }

        def 分派入口(请求:object,响应对象:object):
            '鉴权并解析后立即分发；不等待规则结算'
            try:
                方法=请求.method
                if 方法!='POST':
                    响应对象.setHeader('allow','POST')
                    raise 网络钩子http错误(405,'不允许该方法')
                头表=请求.headers
                内容类型=头表['content-type'] if 'content-type' in 头表 else None
                类型文本=内容类型
                if 类型文本 is None:
                    是json=False
                elif isinstance(类型文本,list):
                    if len(类型文本)==0:
                        是json=False
                    else:
                        类型文本=类型文本[0]
                        部分=[类型段.strip() for 类型段 in str(类型文本).split(';')]
                        if len(部分)==0 or 部分[0].lower()!='application/json':
                            是json=False
                        elif len(部分)==1:
                            是json=True
                        elif len(部分)!=2:
                            是json=False
                        else:
                            是json=部分[1].lower() in ('charset=utf-8','charset="utf-8"')
                else:
                    部分=[类型段.strip() for 类型段 in str(类型文本).split(';')]
                    if len(部分)==0 or 部分[0].lower()!='application/json':
                        是json=False
                    elif len(部分)==1:
                        是json=True
                    elif len(部分)!=2:
                        是json=False
                    else:
                        是json=部分[1].lower() in ('charset=utf-8','charset="utf-8"')
                if not 是json:
                    raise 网络钩子http错误(415,'内容类型必须是 application/json')
                头表长度=请求.headers
                if 'content-length' not in 头表长度:
                    声明长度=None
                else:
                    长度头=头表长度['content-length']
                    if isinstance(长度头,list):
                        if len(长度头)==0:
                            声明长度=None
                        else:
                            长度头=长度头[0]
                            文本=str(长度头)
                            if 文本=='' or not 文本.isdigit() or (文本!='0' and 文本.startswith('0')):#禁止前导零
                                raise 网络钩子http错误(400,'invalid Content-Length')
                            声明长度=int(文本)
                    else:
                        文本=str(长度头)
                        if 文本=='' or not 文本.isdigit() or (文本!='0' and 文本.startswith('0')):#禁止前导零
                            raise 网络钩子http错误(400,'invalid Content-Length')
                        声明长度=int(文本)
                if 声明长度 is not None and 声明长度>配置['maxBodyBytes']:
                    raise 网络钩子http错误(413,'请求体过大')
                块列表=[]
                大小=0
                while True:
                    片段=请求.read(65536)
                    if len(片段)==0:
                        break
                    if isinstance(片段,str):
                        片段=片段.encode('utf-8')
                    大小+=len(片段)
                    if 大小>配置['maxBodyBytes']:
                        raise 网络钩子http错误(413,'请求体过大')
                    块列表.append(片段)
                try:
                    正文=b''.join(块列表).decode('utf-8')#严格 UTF-8
                except UnicodeDecodeError:
                    raise 网络钩子http错误(400,'请求体不是合法的 UTF-8')
                签名=请求头工具.读取必填头(请求,'x-hub-signature-256')
                投递号=请求头工具.读取必填头(请求,'x-github-delivery')
                事件名=请求头工具.读取必填头(请求,'x-github-event')
                凭据=上下文.credentials.解析(配置['secretEnv'])
                if 凭据 is None or 凭据.解析值=='':
                    raise 网络钩子http错误(503,'GitHub webhook 密钥不可用')
                if not 签名.startswith('sha256='):
                    签名有效=False
                else:
                    期望=签名[7:]
                    实际=hmac.new(凭据.解析值.encode('utf-8'),正文.encode('utf-8'),hashlib.sha256).hexdigest()
                    签名有效=hmac.compare_digest(期望,实际)
                if not 签名有效:
                    raise 网络钩子http错误(401,'webhook 签名无效')
                try:
                    载荷对象=json.loads(正文)
                except json.JSONDecodeError:
                    raise 网络钩子http错误(400,'请求体不是合法 JSON')
                if 载荷对象 is None or not isinstance(载荷对象,dict):
                    raise 网络钩子http错误(400,'GitHub webhook 载荷必须是 JSON 对象')
                try:
                    载荷=json值工具.快照json值(载荷对象)
                except ValueError:
                    raise 网络钩子http错误(400,'GitHub webhook 载荷不是无损 JSON') from None
                投递={
                    'kind':'github',
                    'source':标识构造工具.标识构造(配置['source']),
                    'deliveryId':标识构造工具.标识构造(投递号),
                    'event':{'name':事件名,'payload':载荷},
                    'receivedAt':当前毫秒(),#纪元毫秒
                }
                try:
                    上下文.webhookRuntime.dispatch(投递)#即发即弃，不等规则返回
                except 网络钩子错误:
                    上下文.日志.警告('webhook-github: dispatch unavailable')
                    raise 网络钩子http错误(503,'webhook 运行时不可用')
                响应工具.发送响应(响应对象,202)
            except 网络钩子http错误 as 错误:
                消息=错误.args[0] if len(错误.args)>0 else None#可回写的安全消息
                响应工具.发送响应(响应对象,错误.状态码,消息)
            except (TypeError,OSError,UnicodeDecodeError):
                上下文.日志.警告('webhook-github: request failed')
                响应工具.发送响应(响应对象,503,'webhook 入口不可用')

        路由={
            'kind':'exact',
            'path':配置值.path,
            'handler':分派入口,
        }
        def 挂路由():
            '登记精确路径'
            return 上下文.webServer.登记路由(路由)
        上下文.副作用(挂路由,f'webhook-github: {配置值.path}')

default=web钩子_github插件
