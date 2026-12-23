'''调试端点由启动路径直接调用，不经 cordis，挂在主 web 同一端口的 /__debug__ 上。建树失败时用同一份中间件在该端口临时服务，同一时刻只有一份在监听。'''
from __future__ import annotations
from collections.abc import Callable as 可调用
from .页面服务 import 调试中间件,写应答,路径首页
from .现场 import 调试现场

__all__=['准备','调试中间件工厂','起降级服务']


def 准备()->调试现场:
    '建现场。此时不占端口、不起线程，启动路径上一次收集都不做'
    return 调试现场()


def 调试中间件工厂(现场:调试现场)->可调用:
    '交给主 web 的工厂。bind 前调用一次，返回包好的应用'
    def 造(内层应用:可调用)->调试中间件:
        return 调试中间件(内层应用,现场)
    return 造


def _只认调试的内层(environ:dict,start_response:可调用)->list:
    '降级时的内层：除调试路径之外一律 503，并告诉人主页面为什么不在'
    return 写应答(start_response,
        '主页面没有起来：这棵树在建树阶段就失败了，所以只有调试端点。\n'
        '去 '+路径首页+' 看原因。\n','text/plain; charset=utf-8','503 Service Unavailable')


def 起降级服务(现场:调试现场,主机:str,端口:int)->tuple:
    '建树失败时的唯一监听者，返回服务器和端口。serve_forever 放在主线程，线程里抛错没人看见，端口占用原样抛出'
    from werkzeug.serving import make_server as 制作服务器
    应用=调试中间件(_只认调试的内层,现场)
    服务器=制作服务器(主机,端口,应用,threaded=True)
    return 服务器,服务器.server_port
