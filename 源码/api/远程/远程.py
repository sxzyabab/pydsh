'远程贡献组装的宿主入口：把选定的 Cordis 事件交给网关转发'
from __future__ import annotations
lazy import os
lazy from collections import deque
lazy from collections.abc import Callable as 可调用
lazy from concurrent.futures import Future as 异步结果
lazy from threading import Condition as 条件变量
lazy from typing import TYPE_CHECKING as 仅类型检查
lazy from ...内核.作用域 import 作用域载体
lazy from ...类型化远程调用.协议 import 远程json工具,协议消息错误
lazy from .远程事件 import 远程转发事件
if 仅类型检查:
    from ...依赖.cordis import 上下文

__all__=['远程事件队列','远程事件队列源插件']

class 远程事件队列源插件:
    '登记本应用选定的 Cordis 事件源'
    依赖=['typertGateway']#网关拥有物理 Remote 流

    def __init__(自身,上下文:上下文):
        '记下上下文'
        自身.上下文=上下文

    def 初始化(自身):
        '把白名单上的 Cordis 事件登记成网关的转发源'
        上下文=自身.上下文

        def 登记()->可调用:
            '把事件源交给网关，返回拆除器'
            def 打开()->object:
                '挂上白名单监听并交出迭代器'
                队列=远程事件队列()
                拆除表=[]
                for 条目 in 远程转发事件:
                    事件=条目.事件名
                    if 条目.模式=='emit':
                        def 发射(*位置参数:object,事件名:str=事件,目标:远程事件队列=队列,资源表:tuple=条目.资源表):
                            '把 emit 参数推进队列。参数必须是无损 JSON'
                            参数=list(位置参数)
                            for 下标,参数值 in enumerate(参数):
                                if not 远程json工具.是否远程json值(参数值):
                                    raise 协议消息错误(f'转发的宿主事件 "{事件名}" 第 {下标} 个参数不是无损 JSON 数据')
                            帧={'event':事件名,'args':参数}
                            if len(资源表)>0:
                                帧['resources']={资源.种类:资源.读取标识 for 资源 in 资源表}
                            目标.推入帧(帧)
                        拆除表.append(上下文.监听(事件,发射))
                    else:
                        def 转发作用域瀑布(*位置参数:object,事件名:str=事件,目标:远程事件队列=队列)->object:
                            '把作用域瀑布交给网关。客户端回结果前阻塞，然后返回结果或抛出'
                            if len(位置参数)>=3:
                                载体,请求,下一步=位置参数[0],位置参数[1],位置参数[2]
                            else:
                                载体,请求,下一步=None,位置参数[0],位置参数[1]
                            载体智能体:object|None=作用域载体.获取键(载体)#载体 this 上的智能体
                            if 载体智能体 is None:
                                return 下一步()
                            if isinstance(请求,dict) and 'agent' in 请求:
                                智能体:object=请求['agent']
                            else:
                                智能体:object=getattr(请求,'agent',None)
                            if 智能体 is None or 智能体 is not 载体智能体:
                                raise TypeError(f'转发的作用域事件 "{事件名}" 必须直接携带其智能体')
                            结局=异步结果()
                            def 记下首次结果(结果值:object=None,失败:BaseException|None=None):
                                '只接受第一次结果'
                                if 结局.done():
                                    return
                                if 失败 is not None:
                                    结局.set_exception(失败)
                                else:
                                    结局.set_result(结果值)
                            def 解决结局(收到结局:object):
                                '客户端给出结果，或把这一环交给下一个监听'
                                if isinstance(收到结局,dict) and 收到结局.get('kind')=='result':
                                    记下首次结果(收到结局.get('value'))
                                    return
                                try:
                                    记下首次结果(下一步())
                                except Exception as 错误:#下一环的失败写进结局，等的人再抛
                                    记下首次结果(失败=错误)
                            def 拒绝(错误:object):
                                '客户端失败'
                                if isinstance(错误,BaseException):
                                    记下首次结果(失败=错误)
                                else:#不是异常就包成 RuntimeError，等的人能抛
                                    记下首次结果(失败=RuntimeError(str(错误)))
                            派发={
                                'event':事件名,'request':请求,
                                'context':{'value':智能体.ctx,'subject':智能体,'agentId':智能体.id},
                                'resolve':解决结局,'reject':拒绝,
                            }
                            if not 目标.推入帧(派发):
                                return 下一步()
                            return 结局.result()
                        拆除表.append(上下文.监听(事件,转发作用域瀑布))

                def 清理():
                    '拆除这一次源挂上的监听'
                    for 拆除 in 拆除表:
                        拆除()
                return 队列.迭代(清理)
            return 上下文.typertGateway.登记远程事件(打开,{'home':os.path.expanduser('~')})#家目录随事件源登记
        上下文.副作用(登记,'api-remotes: 转发的 Cordis 事件源')#源和监听随这条纤程拆除

class 远程事件队列:
    '把同步 Cordis 监听接到可拉取迭代'
    def __init__(自身):
        '构造空队列'
        自身._缓冲=deque()
        自身._条件=条件变量()
        自身._已结束=False

    def 推入帧(自身,帧:dict)->bool:
        '入队一帧。已经结束则拒绝，返回是否收下'
        with 自身._条件:
            if 自身._已结束:
                return False
            自身._缓冲.append(帧)
            自身._条件.notify_all()
            return True

    def 结束(自身):
        '标记结束并叫醒拉取。重复调用无事'
        with 自身._条件:
            if 自身._已结束:
                return
            自身._已结束=True
            自身._条件.notify_all()

    def 迭代(自身,清理:可调用):
        '拉取直至结束。离开时结束队列并拆除监听'
        try:
            while True:
                with 自身._条件:
                    while len(自身._缓冲)==0 and not 自身._已结束:
                        自身._条件.wait()#等推入或结束
                    if len(自身._缓冲)==0:
                        return
                    帧=自身._缓冲.popleft()
                yield 帧
        finally:
            自身.结束()
            清理()

default=远程事件队列源插件
