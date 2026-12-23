'把变更请求绑到创建、推送或跟踪它们的会话，并监视还可见的那些'
from __future__ import annotations
from collections.abc import Callable as 可调用
from typing import TYPE_CHECKING as 仅类型检查
import json,threading
from dataclasses import dataclass as 数据类
from ...依赖.工具 import 设置内部数据
from ...依赖.cordis import 服务
from ...内核.会话 import 插件记录工具
from ...工具.超时 import 定时器延迟上限毫秒
from ...基础设施.通用工具 import 是否整值数
from ..代码托管 import 变更请求键
from .类型 import 绑定记录
from .命令 import 同一变更请求网址
from .投影 import 变更请求投影
from .引用查找 import 观察引用
from . import 引用,类型,投影,命令,引用查找
if 仅类型检查:
    from ...依赖.cordis import 上下文
    from ...内核.会话 import 会话,会话事件

__all__=['配置','代码托管会话插件','绑定记录','变更请求投影']

@数据类(frozen=True)
class 会话监视:
    '一个会话上还可见的变更请求。绑定数组换成新的一份时按身份写回'
    监听:set
    绑定:object
    代码托管监视:dict

@数据类(frozen=True)
class 会话发现配置:
    '校验后的会话变更请求发现截止'
    发现超时毫秒:int

class 配置模式:
    '一次分支查找的截止。缺省 30000 毫秒'
    def 校验数据(自身,数据:dict|None=None)->会话发现配置:
        '没写 discoveryTimeoutMs 时用 30000。范围留到构造时检查'
        if 数据 is None:
            数据={}
        if not isinstance(数据,dict):
            raise TypeError('forge-session 配置必须是对象')
        超时=30000
        if 'discoveryTimeoutMs' in 数据 and 数据['discoveryTimeoutMs'] is not None:
            超时=数据['discoveryTimeoutMs']
        return 会话发现配置(超时)

配置=配置模式()

class 代码托管会话插件(服务):
    '从命令结果和绑定得到变更请求，并轮询还可见的'
    依赖=['forge','sessions','sessionProjections']
    Config=配置

    def __init__(自身,上下文:上下文,配置值:object=None):
        '校验发现截止，卸下时等到还没完成的查找'
        super().__init__(上下文,'forgeSession')
        if not isinstance(配置值,会话发现配置):
            配置值=配置.校验数据({} if not isinstance(配置值,dict) else 配置值)
        超时=配置值.发现超时毫秒
        if not 是否整值数(超时) or 超时<=0 or 超时>定时器延迟上限毫秒:
            raise RuntimeError('forge-session：discoveryTimeoutMs 必须是不大于 '+str(定时器延迟上限毫秒)+' 的正整数')
        自身.发现超时毫秒=int(超时)
        自身.锁=threading.RLock()
        自身.监视中={}
        自身.发现中=set()
        设置内部数据(自身,服务.初始化,自身.初始化)
        def 装停止():
            '卸下时等已经开始的查找结束'
            def 拆():
                '等发现线程结束'
                with 自身.锁:
                    线程表=list(自身.发现中)
                for 线程 in 线程表:
                    if 线程 is not threading.current_thread():
                        线程.join()
            return 拆
        上下文.副作用(装停止,'forge-session: stop discovery')

    def 初始化(自身):
        '投影登记好之后再听会话事件，避免读到还没折上的状态'
        拆除投影=自身.ctx.sessionProjections.登记(变更请求投影)
        def 卸下投影():
            '服务拆除时卸下这个投影'
            def 拆():
                '调用登记返回的拆除器'
                拆除投影()
            return 拆
        自身.ctx.副作用(卸下投影,'forge-session: projection')
        def 会话事件(派发对象:object,会话:会话,事件:会话事件):
            '推送结果和绑定记录到达后发现，并刷新监视'
            自身._反应(会话,事件)
        自身.ctx.监听('session/event',会话事件)
        def 记录引用(会话:会话,网址:str):
            '还没有这条绑定时追加 reference。已经隐藏的不恢复'
            if any(同一变更请求网址(绑定项['url'],网址) for 绑定项 in 自身._状态(会话)['bindings']):
                return
            插件记录工具.追加插件记录(会话,绑定记录,{'action':'reference','url':网址})
        观察引用(自身.ctx,自身.发现超时毫秒,记录引用)
        def 提供方变了(*_参数:object):
            '提供方变化后，已有监视按新的认领结果重接轮询'
            with 自身.锁:
                快照=list(自身.监视中.items())
            for 会话,监视 in 快照:
                with 自身.锁:
                    if 自身.监视中.get(会话) is not 监视:
                        continue
                自身._同步(监视)
                自身._通知(监视)
        自身.ctx.监听('forge/providers-changed',提供方变了)

    def 列出变更请求(自身,会话:会话)->list:
        '按首次记录的顺序返回还没隐藏的绑定，每条带上最近一次轮询'
        return 自身._条目(自身._状态(会话)['bindings'])

    def 跟踪(自身,会话:会话,网址:str):
        '按提供方的规范网址绑定，或恢复已隐藏的绑定。没有提供方认出这个网址就抛错'
        引用=自身.ctx.forge.从网址找变更请求(网址)
        if 引用 is None:
            raise RuntimeError('forge-session：没有 forge 提供方认得 '+json.dumps(网址))
        规范=自身.ctx.forge.变更请求网址(引用)
        for 绑定 in 自身._状态(会话)['bindings']:
            if 同一变更请求网址(绑定['url'],规范):
                if 绑定['dismissed']:
                    插件记录工具.追加插件记录(会话,绑定记录,{'action':'track','url':规范})
                return
        插件记录工具.追加插件记录(会话,绑定记录,{'action':'track','url':规范})

    def 发现分支(自身,会话:会话,远端:str,分支:str):
        '查找这个远端上以该分支为头的打开变更请求。记录完或失败后才返回'
        自身._发现(会话,远端,分支,True)

    def 隐藏(自身,会话:会话,网址:str):
        '隐藏一条还可见的绑定。没绑过或已经隐藏的网址不写日志'
        for 绑定 in 自身._状态(会话)['bindings']:
            if (not 绑定['dismissed']) and 同一变更请求网址(绑定['url'],网址):
                插件记录工具.追加插件记录(会话,绑定记录,{'action':'dismiss','url':绑定['url']})
                return

    def 监视(自身,会话:会话,监听:可调用)->可调用:
        '在调用方纤程上监视可见变更请求。返回停止这一次监视的函数'
        def 装():
            '第一条监视先接上轮询，再收下监听'
            监视,新建=自身._确保监视(会话)
            if 新建:
                自身._同步(监视)
            with 自身.锁:
                监视.监听.add(监听)
            def 拆():
                '最后一个监听离开时停掉轮询'
                with 自身.锁:
                    监视.监听.discard(监听)
                    if len(监视.监听)>0:
                        return
                    if 自身.监视中.get(会话) is 监视:
                        自身.监视中.pop(会话,None)
                    停止表=list(监视.代码托管监视.values())
                    监视.代码托管监视.clear()
                for 停止 in 停止表:
                    停止()
            return 拆
        拆除=自身.所属上下文.副作用(装,'forgeSession.watch()')
        def 停止监视():
            '卸下这一次监视'
            拆除()
        return 停止监视

    def _状态(自身,会话:会话)->dict:
        '读 forgeChangeRequests。注册表上的方法是 状态'
        return 自身.ctx.sessionProjections.状态(会话,'forgeChangeRequests')

    def _条目(自身,绑定表:list)->list:
        '跳过已隐藏的。没有提供方时 ref 和 update 都是 None'
        结果=[]
        for 绑定 in 绑定表:
            if 绑定['dismissed']:
                continue
            引用=自身.ctx.forge.从网址找变更请求(绑定['url'])
            更新=None
            if 引用 is not None:
                更新=自身.ctx.forge.获取最新(引用)
            结果.append({'url':绑定['url'],'origin':绑定['origin'],'ref':引用,'update':更新})
        return 结果

    def _确保监视(自身,会话:会话)->tuple:
        '返回监视和是否刚建。刚建的还没有接上轮询'
        with 自身.锁:
            现有监视=自身.监视中.get(会话)
        if 现有监视 is not None:
            return 现有监视,False
        绑定=自身._状态(会话)['bindings']
        with 自身.锁:
            现有监视=自身.监视中.get(会话)
            if 现有监视 is not None:
                return 现有监视,False
            监视=会话监视(set(),绑定,{})
            自身.监视中[会话]=监视
        return 监视,True

    def _同步(自身,监视:会话监视):
        '只轮询提供方认得出的可见变更请求'
        #先按当前绑定算出还要轮询的键
        with 自身.锁:
            绑定=监视.绑定
        需要={}
        for 条目 in 自身._条目(绑定):
            if 条目['ref'] is not None:
                需要[变更请求键(条目['ref'])]=条目['ref']
        with 自身.锁:
            现有=list(监视.代码托管监视.items())
        #多出来的停掉；缺的接上，接上时别人已接就卸掉这次
        for 请求键,停止 in 现有:
            if 请求键 in 需要:
                continue
            停止()
            with 自身.锁:
                if 监视.代码托管监视.get(请求键) is 停止:
                    del 监视.代码托管监视[请求键]
        for 请求键,引用 in 需要.items():
            with 自身.锁:
                if 请求键 in 监视.代码托管监视:
                    continue
            def 轮询到了(*_参数:object,当前:会话监视=监视):
                '轮询有结果时把整份可见列表交给监听'
                自身._通知(当前)
            停止=自身.ctx.forge.监视(引用,轮询到了)
            with 自身.锁:
                if 请求键 in 监视.代码托管监视:
                    多余=停止
                else:
                    监视.代码托管监视[请求键]=停止
                    多余=None
            if 多余 is not None:
                多余()

    def _通知(自身,监视:会话监视):
        '监听抛错只记日志，后面的监听继续收'
        with 自身.锁:
            绑定=监视.绑定
            监听表=list(监视.监听)
        列表=自身._条目(绑定)
        for 监听 in 监听表:
            try:
                监听(列表)
            except Exception as 错误:
                自身.ctx.日志.警告('forge-session：变更请求监听失败：'+监听文本(错误))

    def _反应(自身,会话:会话,事件:会话事件):
        '只对这次结果新报上来的推送做发现。绑定数组换了才刷新监听'
        记录=插件记录工具.解析插件记录(事件)
        if 事件.类型!='tool/result' and (记录 is None or 记录['type']!=绑定记录):
            return
        状态=自身._状态(会话)
        for 推送 in 状态['pushes']:
            if 推送['seq']==事件.序号:
                自身._发现(会话,推送['remote'],推送['branch'],False)
        with 自身.锁:
            监视=自身.监视中.get(会话)
            if 监视 is None or 监视.绑定 is 状态['bindings']:
                return
            object.__setattr__(监视,'绑定',状态['bindings'])#冻结记录按身份认这一次监视
        自身._同步(监视)
        自身._通知(监视)

    def _发现(自身,会话:会话,远端:str,分支:str,等待:bool):
        '没有提供方认领这个远端时直接返回。等待为真时等到查找结束'
        仓库=自身.ctx.forge.从远端找仓库(远端)
        if 仓库 is None:
            return
        完成=threading.Event()
        def 工作():
            '查找失败只记警告'
            try:
                自身._查找(会话,仓库,分支)
            except Exception as 错误:
                自身.ctx.日志.警告('forge-session：查找分支 '+分支+' 的变更请求失败：'+str(错误))
            finally:
                with 自身.锁:
                    自身.发现中.discard(threading.current_thread())
                完成.set()
        线程=threading.Thread(target=工作,daemon=True)
        with 自身.锁:
            线程.start()
            自身.发现中.add(线程)
        if 等待:
            完成.wait()

    def _查找(自身,会话:会话,仓库:dict,分支:str):
        '查找打开的变更请求。墙钟到点在这次调用返回后抛出 FORGE_DISCOVERY_TIMEOUT'
        from ...工具.超时 import 到点句柄,取超时
        时限=到点句柄.建立截止(自身.发现超时毫秒,'FORGE_DISCOVERY_TIMEOUT')
        try:
            引用表=自身.ctx.forge.按头查找(仓库,分支,None)
            到期=取超时(时限,'FORGE_DISCOVERY_TIMEOUT')
            if 到期 is not None:
                raise 到期
            for 引用 in 引用表:
                if 自身.ctx.sessions.获取(会话.id) is not 会话:
                    return
                网址=自身.ctx.forge.变更请求网址(引用)
                if any(同一变更请求网址(绑定项['url'],网址) for 绑定项 in 自身._状态(会话)['bindings']):
                    continue
                插件记录工具.追加插件记录(会话,绑定记录,{'action':'discover','url':网址})
        finally:
            时限.释放()

def 监听文本(错误:object)->str:
    '异常写成名字加消息，对齐 Error 的文本'
    if isinstance(错误,BaseException):
        消息=str(错误)
        名字=type(错误).__name__
        if 消息=='':
            return 名字
        return 名字+': '+消息
    return str(错误)

default=代码托管会话插件
