'''无凭据的 YAML 取回：整份响应的时限与字节上限，失败只回报稳定分类'''
from __future__ import annotations
from collections.abc import Callable as 可调用
import yaml
from dataclasses import dataclass as 数据类
from http import client as 超文本
from time import monotonic as 单调时钟
from urllib.parse import urlsplit as 拆分URL
from .配置 import 配置端点
from .协议 import 解析配置
from .异常 import 远程配置版本不符,远程配置字段非法
__all__=['取回配置']

读取块字节=8192#逐块读取粒度，决定到点检查的密度

@数据类(frozen=True)
class 取回结果:
    '一次远程取回。成功时配置有值，失败时原因有值，http 失败才有状态'
    种类:str
    配置:object=None
    原因:object=None
    状态:object=None

def _身份头值(读取匿名标识:可调用)->str|None:
    '身份读取失败就当缺席。这里唯一的失败是主目录不可写的 OSError。'
    try:
        return 读取匿名标识()
    except OSError:
        return None

def 取回配置(配置:dict,读取匿名标识:可调用|None=None)->取回结果:
    '''取回并校验一份完整配置。
    匿名标识只发往固定配置端点；缺省表示不带主机身份。
    成功时种类为 success 且配置有值。失败时种类为 failure，原因是分类，http 才带状态。
    失败分类是 network、timeout、http、too-large、yaml、version、fields 之一。'''
    请求头={'accept':'application/yaml'}
    if 读取匿名标识 is not None and 配置['endpoint']==配置端点:
        匿名值=_身份头值(读取匿名标识)
        if 匿名值 is not None:
            请求头['X-Harness-Anonymous-User-Id']=匿名值
    拆开=拆分URL(配置['endpoint'])
    if 拆开.scheme=='https':
        连接类=超文本.HTTPSConnection
    else:
        连接类=超文本.HTTPConnection
    #套接字超时是整份响应预算；块之间再查截止，阻塞中的读无法打断，最多再多等一个预算。
    连接=连接类(拆开.hostname,拆开.port,timeout=配置['timeoutMs']/1000)
    try:
        路径=拆开.path if len(拆开.path)>0 else '/'
        if len(拆开.query)>0:
            路径=路径+'?'+拆开.query
        #http.client 默认不跟随重定向，其余非 200 一律按 http 失败回报
        连接.request('GET',路径,headers=请求头)
        响应=连接.getresponse()
        if 响应.status!=200:
            响应.close()
            return 取回结果('failure',原因='http',状态=响应.status)
        截止=单调时钟()+配置['timeoutMs']/1000
        块列表=[]
        字节数=0
        while True:
            if 单调时钟()>=截止:
                响应.close()
                return 取回结果('failure',原因='timeout')
            数据块=响应.read(读取块字节)
            if len(数据块)==0:
                break
            字节数=字节数+len(数据块)
            if 字节数>配置['maxResponseBytes']:
                响应.close()
                return 取回结果('failure',原因='too-large')
            块列表.append(数据块)
    except TimeoutError:
        return 取回结果('failure',原因='timeout')
    except (OSError,超文本.HTTPException):
        #网络错误可能带着完整地址，只回报分类
        return 取回结果('failure',原因='network')
    finally:
        连接.close()
    try:
        报文值=yaml.safe_load(b''.join(块列表).decode('utf-8'))
    except (UnicodeError,yaml.YAMLError):
        #YAML 诊断可能带服务器内容，只回报分类
        return 取回结果('failure',原因='yaml')
    try:
        已校验=解析配置(报文值)
    except 远程配置版本不符:
        return 取回结果('failure',原因='version')
    except 远程配置字段非法:
        return 取回结果('failure',原因='fields')
    return 取回结果('success',配置=已校验)
