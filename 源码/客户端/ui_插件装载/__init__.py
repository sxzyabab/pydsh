'''插件装载页的包根：导入全部子模块，并提供注册表探测服务。

`插件注册表探测` 在宿主上比公开 npm 源的 HTTPS 应答，界面自己决定最初选哪一个。'''
from __future__ import annotations
import threading
import time
import urllib.error
import urllib.request
from collections.abc import Callable as 可调用
from concurrent.futures import Future
from typing import TYPE_CHECKING as 仅类型检查
from urllib.parse import urlparse,urlunparse
from ...依赖.schemastery import 布尔字段,正整数字段,自然数字段
from ...工具.超时 import 定时器延迟上限毫秒
from ...依赖.cordis import 服务
if 仅类型检查:
    from ...依赖.cordis import 上下文
from . import (
    常量,
    构件,
    呈现,
    槽位约定,
    配置账本,
    骨架,
    画稿与预览,
    来源与行区,
    卡片,
    详情,
    包详情,
    对话框,
    安装规格,
    安装结果,
    安装对话框,
    装载存储,
    装载控制,
    装载刷新面,
    装载对话框面,
    装载结算面,
    装载启停面,
    装载控制规格,
    装载面板,
    装载页面板,
    插件刷新浮动提示,
    插件面板图标,
    应用入口,
    异常,
    样式_插件装载页,
)
from .应用入口 import 插件装载界面插件,命名空间,面板标识
from .装载页面板 import 插件装载页

__all__=[
    '常量','构件','呈现','槽位约定','配置账本','骨架','画稿与预览','来源与行区',
    '卡片','详情','包详情','对话框','安装规格','安装结果','安装对话框','装载存储','装载控制',
    '装载控制规格','装载面板','装载页面板','插件装载页','插件刷新浮动提示','插件面板图标','应用入口','异常',
    '样式_插件装载页',
    '插件装载界面插件','插件注册表探测','配置',
]

配置={
    'registryProbeEnabled':布尔字段(默认值=True),
    'registryProbeTimeoutMs':正整数字段(默认值=1500,最小=1,最大=定时器延迟上限毫秒),
    'registryProbeCacheTtlMs':自然数字段(默认值=300000),
}

探测端点=(
    'https://registry.npmjs.org/-/ping',
    'https://registry.npmmirror.com/-/ping',
)


class 拒绝重定向(urllib.request.HTTPRedirectHandler):
    '重定向即失败，对齐 fetch 的 redirect error'
    def redirect_request(自身,请求:object,响应:object,码:int,消息:str,头:object,新址:object):
        '不跟随重定向'
        raise urllib.error.HTTPError(请求.full_url,码,消息,头,None)


打开器=urllib.request.build_opener(拒绝重定向())


class 插件注册表探测(服务):
    '在宿主上比公开注册表的 HTTPS 应答。界面拥有最初的选择'
    Config=配置

    def __init__(自身,上下文:上下文,配置值:object=None):
        '记下期限和缓存，卸载时等还在飞的探测'
        super().__init__(上下文,'pluginRegistryProbe')
        自身.启用=自身.读配置(配置值,'registryProbeEnabled',True) is not False
        自身.超时毫秒=自身.读配置(配置值,'registryProbeTimeoutMs',1500)
        自身.缓存毫秒=自身.读配置(配置值,'registryProbeCacheTtlMs',300000)
        自身.进行中=None
        自身.缓存=None
        自身.锁=threading.Lock()

        def 登记寿命()->可调用:
            '卸载时等这次探测结束'
            def 清理():
                '等共享的那次探测'
                进行=自身.进行中
                if 进行 is not None:
                    进行.result()
            return 清理
        上下文.副作用(登记寿命)

    @staticmethod
    def 读配置(配置值:object,键:str,缺省:object)->object:
        '配置缺席时用模式里的缺省'
        if not isinstance(配置值,dict) or 键 not in 配置值:
            return 缺省
        return 配置值[键]

    @staticmethod
    def 注册表根(端点:str)->str:
        'ping 地址对应的注册表根'
        解析=urlparse(端点)
        return urlunparse((解析.scheme,解析.netloc,'/','','',''))

    def 最快(自身)->str|None:
        '并行探测 npm 与 npmmirror。并发读者共用一次探测'
        if 自身.启用 is not True:
            return None
        现在=time.time()*1000
        if 自身.缓存 is not None and 自身.缓存['expiresAt']>现在:
            return 自身.缓存['registry']
        with 自身.锁:
            进行=自身.进行中
            发起=进行 is None
            if 发起:
                进行=Future()
                自身.进行中=进行
        if 发起:
            try:
                进行.set_result(自身.探测())
            except Exception as 错误:
                进行.set_exception(错误)
            finally:
                with 自身.锁:
                    自身.进行中=None
        return 进行.result()

    def 探测(自身)->str|None:
        '谁先成功用谁。另一个请求结束后关掉响应体'
        完成=threading.Event()
        命中={'注册表':None}
        命中锁=threading.Lock()
        超时秒=自身.超时毫秒/1000

        def 探(端点:str):
            '请求一个 ping。成功则记下注册表根。另一路已经成功也不停这一次'
            try:
                请求=urllib.request.Request(端点,method='GET')
                响应=打开器.open(请求,timeout=超时秒)
            except Exception:
                return
            try:
                状态=响应.status
                if 状态>=200 and 状态<300:
                    with 命中锁:
                        if 命中['注册表'] is None:
                            命中['注册表']=自身.注册表根(端点)
                            完成.set()
            finally:
                响应.close()

        # 两路同时 ping，到时收束线程，把赢家放进缓存
        线程=[]
        for 端点 in 探测端点:
            线=threading.Thread(target=探,args=(端点,))
            线.start()
            线程.append(线)
        完成.wait(超时秒)
        完成.set()
        for 线 in 线程:
            线.join()
        自身.缓存={'registry':命中['注册表'],'expiresAt':time.time()*1000+自身.缓存毫秒}
        return 命中['注册表']


default=插件装载界面插件
