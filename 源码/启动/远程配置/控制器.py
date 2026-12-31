'''远程配置的生命周期：缓存装载、取回、退避排期与拆除。网络或持久化失败时当前值仍可用'''
from __future__ import annotations
lazy from collections.abc import Callable as 可调用
lazy from typing import TYPE_CHECKING as 仅类型检查
lazy import random,threading,yaml
lazy from http import client as 超文本
lazy from time import monotonic as 单调时钟
lazy from urllib.parse import urlsplit as 拆分URL
lazy from ...基础设施.通用工具 import 当前毫秒
lazy from ...依赖.cordis import 服务
lazy from ...依赖.工具 import 深入比较
lazy from ...存储.存储 import 存储错误
lazy from ...存储.存储域 import 域错误
lazy from ...工具.线程调度 import 线程调度器
lazy from ...身份.匿名用户id import 匿名用户id工具
lazy from .配置 import 配置端点,取回策略
lazy from .协议 import 默认特性,快照工具,报文工具
lazy from .请求 import 取回结果
lazy from .异常 import 远程配置版本不符,远程配置字段非法
lazy from .缓存 import 域缓存
lazy from .日志 import 桥接日志
if 仅类型检查:
    from ...依赖.cordis import 上下文
__all__=['配置控制器','远程配置服务']

缓存失败类型=(域错误,存储错误,OSError)#缓存适配器可能抛出的全部类型
线程收尾宽限毫秒=5000#整份请求预算之外再留的收尾时间，够缓存落盘与句柄关闭
读取块字节=8192#逐块读取粒度，决定到点检查的密度

class 配置控制器:
    '单请求控制器。取回失败期间当前值保持可用；一次取回独占一条 D4 线程，等同单工池'
    def __init__(自身,配置值:取回策略,缓存:域缓存,日志器:桥接日志,读取匿名标识:可调用):
        '先开取回线程；已存快照由那条线程在启动时读一次'
        自身._配置=配置值
        自身._缓存=缓存
        自身._日志=日志器
        自身._读取匿名标识=读取匿名标识
        自身._状态=快照工具.构造快照('default',None,dict(默认特性),None)
        自身._监听表=set()
        自身._监听锁=threading.Lock()#订阅方在调用方线程登记，发布在取回线程
        自身._已持久=None#最后一次确认写进缓存的那份配置
        自身._缓存失败=None#最近一次缓存失败原因，用来压掉重复记录
        自身._停止事件=threading.Event()
        #取回是阻塞 I/O。等待用事件，停止时立刻醒来，不用轮询
        自身._线程项=线程调度器.启动线程('D4',自身._取回线程入口,'远程配置取回')

    def 取(自身)->dict:
        '不触盘不触网读当前快照。之后读到的值可能不同，已给出的快照不会被改'
        return 自身._状态

    def 订阅(自身,监听器:可调用)->可调用:
        '立刻交付当前快照，特性变化才再交付，返回停投器。这里不吞订阅方异常，须自己保证不抛。'
        def 通知(快照:dict):
            '一次交付'
            监听器(快照)

        with 自身._监听锁:
            已停止=自身._停止事件.is_set()
            if not 已停止:
                自身._监听表.add(通知)
        if not 已停止:
            通知(自身._状态)

        def 停投():
            '幂等。已经停止时订阅本就没有登记'
            with 自身._监听锁:
                自身._监听表.discard(通知)
        return 停投

    def 停止(自身):
        '清监听、置停止，再有界等取回线程收尾。拆除路径不抛错'
        with 自身._监听锁:
            自身._监听表.clear()
        自身._停止事件.set()
        线程项=自身._线程项
        if 线程项 is None:
            return
        线程项.线程.join((自身._配置.超时毫秒+线程收尾宽限毫秒)/1000)
        if 线程项.线程.is_alive():
            #线程可能正卡在这次请求的读取上。Python 线程不能被强杀，只能如实报告没等到
            自身._记录({'level':'warn','event':'stopped'})
            return
        自身._线程项=None

    def _记录(自身,记录:dict):
        '补上时刻后交给外部诊断汇。字段名是结构化诊断的线格式，保持上游原文'
        完整={'time':当前毫秒()}
        完整.update(记录)
        自身._日志.写入(完整)

    def _报告缓存失败(自身,原因:str):
        '同一原因连续出现只记一次'
        if 自身._缓存失败!=原因:
            自身._记录({'level':'warn','event':'cache-failed','reason':原因})
        自身._缓存失败=原因

    def _发布(自身,新配置:dict,来源:str,时刻:int):
        '发布新快照。特性变了才通知，只有修订、来源或取回时刻变时不通知'
        已无配置=自身._状态['configuration'] is None
        变了=已无配置 or not 深入比较(自身._状态['features'],新配置['features'])
        快照=快照工具.构造快照(来源,新配置,新配置['features'],时刻)
        自身._状态=快照
        if not 变了:
            return
        with 自身._监听锁:
            待通知=list(自身._监听表)
        for 通知 in 待通知:
            with 自身._监听锁:
                仍在=通知 in 自身._监听表
            if 仍在:
                通知(快照)

    def _取回线程入口(自身):
        '线程入口。这条任务可选，任何意外都只结束它，不影响应用'
        try:
            try:
                自身._运行()
            finally:
                自身._关闭缓存()
        except BaseException:#线程入口允许全收；诊断汇自身再抛只会留下线程栈
            自身._记录({'level':'warn','event':'stopped'})

    def _关闭缓存(自身):
        '取回结束后释放存储'
        try:
            自身._缓存.关闭()
        except 缓存失败类型:
            自身._报告缓存失败('close')

    def _运行(自身):
        '先读缓存并发布，再按每次完成时间排期下一次取回'
        try:
            已存=自身._缓存.读取()
            端点一致=已存 is not None and 已存['endpoint']==自身._配置.端点
            if 端点一致 and not 自身._停止事件.is_set():
                自身._已持久=已存['configuration']
                自身._发布(已存['configuration'],'cache',已存['fetchedAt'])
        except 缓存失败类型:
            #读不出或不合法时不改写缓存内容，之后的成功取回会整份覆盖
            自身._报告缓存失败('read')
        if 自身._停止事件.is_set():
            return
        来源='cache' if 自身._状态['source']=='cache' else 'default'
        记录={'level':'info','event':'loaded','source':来源}
        if 自身._状态['configuration'] is not None:
            记录['revision']=自身._状态['configuration']['revision']
        自身._记录(记录)
        失败次数=0
        上次失败=None#上一次失败的身份，相同失败不重复记录
        while not 自身._停止事件.is_set():
            开始时刻=当前毫秒()
            策略=自身._配置
            读取匿名标识=自身._读取匿名标识
            请求头={'accept':'application/yaml'}
            if 读取匿名标识 is not None and 策略.端点==配置端点:
                try:
                    匿名值=读取匿名标识()
                except OSError:
                    匿名值=None
                if 匿名值 is not None:
                    请求头['X-Harness-Anonymous-User-Id']=匿名值
            拆开=拆分URL(策略.端点)
            if 拆开.scheme=='https':
                连接类=超文本.HTTPSConnection
            else:
                连接类=超文本.HTTPConnection
            #套接字超时是整份响应预算；块之间再查截止，阻塞中的读无法打断，最多再多等一个预算。
            连接=连接类(拆开.hostname,拆开.port,timeout=策略.超时毫秒/1000)
            结果=None
            try:
                路径=拆开.path if len(拆开.path)>0 else '/'
                if len(拆开.query)>0:
                    路径=路径+'?'+拆开.query
                #http.client 默认不跟随重定向，其余非 200 一律按 http 失败回报
                连接.request('GET',路径,headers=请求头)
                响应=连接.getresponse()
                if 响应.status!=200:
                    响应.close()
                    结果=取回结果('failure',原因='http',状态=响应.status)
                else:
                    截止=单调时钟()+策略.超时毫秒/1000
                    块列表=[]
                    字节数=0
                    while True:
                        if 单调时钟()>=截止:
                            响应.close()
                            结果=取回结果('failure',原因='timeout')
                            break
                        数据块=响应.read(读取块字节)
                        if len(数据块)==0:
                            break
                        字节数=字节数+len(数据块)
                        if 字节数>策略.响应字节上限:
                            响应.close()
                            结果=取回结果('failure',原因='too-large')
                            break
                        块列表.append(数据块)
            except TimeoutError:
                结果=取回结果('failure',原因='timeout')
            except (OSError,超文本.HTTPException):
                #网络错误可能带着完整地址，只回报分类
                结果=取回结果('failure',原因='network')
            finally:
                连接.close()
            if 结果 is None:
                try:
                    报文值=yaml.safe_load(b''.join(块列表).decode('utf-8'))
                except (UnicodeError,yaml.YAMLError):
                    #YAML 诊断可能带服务器内容，只回报分类
                    结果=取回结果('failure',原因='yaml')
            if 结果 is None:
                try:
                    已校验=报文工具.解析配置(报文值)
                except 远程配置版本不符:
                    结果=取回结果('failure',原因='version')
                except 远程配置字段非法:
                    结果=取回结果('failure',原因='fields')
            if 结果 is None:
                结果=取回结果('success',配置=已校验)
            if 自身._停止事件.is_set():
                return
            if 结果.种类=='success':
                新配置=结果.配置
                变了=(自身._状态['configuration'] is None
                    or not 深入比较(自身._状态['configuration'],新配置))
                取回时刻=当前毫秒()
                自身._发布(新配置,'remote',取回时刻)
                if 变了 or 失败次数>0:
                    自身._记录({'level':'info','event':'recovered' if 失败次数>0 else 'updated',
                        'revision':新配置['revision'],'failures':失败次数,
                        'durationMs':当前毫秒()-开始时刻})
                失败次数=0
                上次失败=None
                if not 深入比较(自身._已持久,新配置):
                    try:
                        自身._缓存.保存({'endpoint':自身._配置.端点,
                            'fetchedAt':取回时刻,'configuration':新配置})
                        自身._已持久=新配置
                        if 自身._缓存失败 is not None:
                            自身._记录({'level':'info','event':'cache-recovered'})
                        自身._缓存失败=None
                    except 缓存失败类型:
                        #保存可能已经把文件换掉，之后再成功取回时一律重写
                        自身._已持久=None
                        自身._报告缓存失败('write')
                间隔=自身._配置.刷新间隔毫秒
            else:
                退避表=自身._配置.重试间隔表
                间隔=退避表[min(失败次数,len(退避表)-1)]#退避表用完就重复最后一项
                失败次数+=1
            #抖动按比例加减；正数用 int(x+0.5) 对齐上游 Math.round，不用银行家舍入。
            抖动=(random.random()*2-1)*自身._配置.抖动比例
            等待毫秒=max(1,int(间隔*(1+抖动)+0.5))
            if 结果.种类=='failure':
                带状态=结果.状态 is not None
                身份=结果.原因+':'+(str(结果.状态) if 带状态 else '')
                if 身份!=上次失败:
                    失败记录={'level':'warn','event':'request-failed','reason':结果.原因,
                        'failures':失败次数,'durationMs':当前毫秒()-开始时刻,
                        'nextRequestAt':当前毫秒()+等待毫秒}
                    if 带状态:
                        失败记录['status']=结果.状态
                    自身._记录(失败记录)
                上次失败=身份
            自身._停止事件.wait(等待毫秒/1000)

class 远程配置服务(服务):
    '只读内存'
    依赖=['storageDomain']#Cordis 依赖槽
    Config=取回策略#Cordis Config 槽

    def __init__(自身,上下文:上下文,配置值:取回策略):
        '登记 remoteConfig，再在副作用里启动取回。配置已由加载器校验成模型'
        super().__init__(上下文,'remoteConfig')#服务名是线协议，保持上游原文
        自身._控制器=None

        def 登记寿命()->可调用:
            '建控制器，交出停止它的拆除器'
            日志桥=桥接日志(上下文.日志)
            控制器=配置控制器(配置值,域缓存(上下文.storageDomain),日志桥,匿名用户id工具.获取或创建匿名用户id)
            自身._控制器=控制器

            def 拆除():
                '停取回线程并释放存储'
                控制器.停止()
            return 拆除
        上下文.副作用(登记寿命,'remote-config: retrieval')

    def 取(自身)->dict:
        '不触盘不触网读当前快照。之后读到的值可能不同，已给出的快照不会被改'
        return 自身._控制器.取()

    def 订阅(自身,监听器:可调用)->可调用:
        '立刻交付当前快照，之后交付首个可用配置与已知特性的变化。返回停投器'
        return 自身._控制器.订阅(监听器)
