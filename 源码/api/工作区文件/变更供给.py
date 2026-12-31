'同一会话和路径共用一条宿主 changes 流，再扇出给打开的文件'
from __future__ import annotations
lazy from dataclasses import dataclass as 数据类
lazy import json,threading
lazy from collections import deque
lazy from collections.abc import Callable as 可调用
lazy from typing import TYPE_CHECKING as 仅类型检查
lazy from ...基础设施.通用工具 import 路径转正斜杠
lazy from .远程 import 工作区文件远程工具
if 仅类型检查:
    from ...依赖.cordis import 上下文

__all__=['变更供给']

@数据类(frozen=True)
class 待发通知:
    '排队的宿主路径和通知。通知仍是宿主帧'
    宿主路径:object
    通知:object

class 跟随者:
    '一个跟随者的有序通知，由消费方拉取'
    def __init__(自身,离开:可调用):
        '记下注销回调'
        自身._离开=离开
        自身._待发=deque()
        自身._条件=threading.Condition()
        自身._已结束=False
        自身._宿主键=None
        自身._就绪事件=threading.Event()
        自身._就绪值=False
        自身._就绪锁=threading.Lock()#只结算一次就绪

    def 绑定(自身,绝对路径:str):
        '选定排队和以后变更所用的宿主路径'
        自身._宿主键=路径转正斜杠(绝对路径)

    def 启动(自身):
        '宿主已经确认订阅'
        with 自身._就绪锁:
            if 自身._就绪事件.is_set():
                return#保持第一次
            自身._就绪值=True
            自身._就绪事件.set()

    def 推入(自身,通知:dict,键:str):
        '排队一则通知。键是归一后的宿主路径'
        with 自身._条件:#与拉取互斥
            自身._待发.append(待发通知(键,通知))
            自身._条件.notify()

    def 结束(自身):
        '先交完已经排队的，然后结束。就绪若还没结算则是假'
        with 自身._条件:
            自身._已结束=True
            自身._条件.notify()
        with 自身._就绪锁:
            if not 自身._就绪事件.is_set():
                自身._就绪值=False
                自身._就绪事件.set()

    def 拆除(自身):
        '即使消费方还没开始拉取也注销'
        自身._离开()

    def 就绪(自身)->bool:
        '阻塞到宿主确认，或本跟随者在确认前结束'
        自身._就绪事件.wait()
        return 自身._就绪值

    def __iter__(自身):
        '按顺序产出通知。刷新、尚未绑定、或路径相同才交出'
        try:
            while True:
                with 自身._条件:
                    while len(自身._待发)==0 and not 自身._已结束:
                        自身._条件.wait()
                    if len(自身._待发)==0:
                        return
                    下一条=自身._待发.popleft()
                通知=下一条.通知
                if 通知['kind']=='refresh' or 自身._宿主键 is None or 下一条.宿主路径==自身._宿主键:
                    yield 通知
        finally:#break或返回都注销
            自身.拆除()


class 会话供给:
    '一个会话加一条请求路径的流和跟随者'
    def __init__(自身,上下文:上下文,会话标识:str,路径:str,前任:object,关闭后:可调用):
        '记下本树上下文。泵要等调用方把它放进活表后再启动'
        自身._上下文=上下文
        自身._会话标识=会话标识
        自身._路径=路径
        自身._前任=前任#还在关闭的前一条
        自身._关闭后=关闭后
        自身._跟随者集合=set()
        自身._锁=threading.Lock()#跟随者集合和启动旗
        自身._已关闭=False
        自身._已启动=False#收到过 ready
        自身._已确认=False#不是第一条 ready
        自身._泵完=threading.Event()

    def 启动泵(自身):
        '活表已经记下这一条之后再开始消费'
        threading.Thread(target=自身._跑, daemon=True).start()

    def 加入(自身,跟随者:跟随者):
        '宿主路径还不知道时就登记'
        with 自身._锁:
            自身._跟随者集合.add(跟随者)
            已启动=自身._已启动
        if 已启动:
            跟随者.启动()

    def 移除(自身,跟随者:跟随者):
        '注销。最后一个离开就拆掉流'
        with 自身._锁:
            自身._跟随者集合.discard(跟随者)
            空了=len(自身._跟随者集合)==0
        if 空了:
            自身.关闭()

    def _跑(自身):
        '消费完再标记泵结束'
        try:
            自身._泵()
        finally:#无论成败
            自身._泵完.set()#后继可以开

    def _泵(自身):
        '把 ready 和 change 分给跟随者。终态失败安静结束'
        try:
            #等前任卸完。没有作用域就没有流
            if 自身._前任 is not None:
                自身._前任.wait()
            作用域=工作区文件远程工具.解析工作区文件作用域(自身._上下文,自身._会话标识)
            if 作用域 is None:
                return
            for 帧 in 自身._上下文.获取服务('workspaceFiles').跟随变更(作用域,自身._路径,None):
                if 帧['kind']=='ready':
                    #第一条 ready 只放行，之后的要求重新 stat
                    with 自身._锁:
                        自身._已启动=True
                        跟随者列表=list(自身._跟随者集合)
                        要刷新=自身._已确认
                        自身._已确认=True
                    for 跟随者 in 跟随者列表:
                        跟随者.启动()
                        if 要刷新:
                            跟随者.推入({'kind':'refresh'},'')
                elif 帧['kind']=='change':
                    #按归一路径扇出变更或缺失
                    键=路径转正斜杠(帧['change']['absolutePath'])
                    if 'absent' in 帧['change']:
                        通知={'kind':'absent'}
                    else:
                        通知={'kind':'changed','version':帧['change']['version']}
                    with 自身._锁:
                        跟随者列表=list(自身._跟随者集合)
                    for 跟随者 in 跟随者列表:
                        跟随者.推入(通知,键)
                else:#不认识的帧
                    raise RuntimeError('意外的工作区文件监视帧：'+json.dumps(帧,ensure_ascii=False,separators=(',',':')))
        except Exception:#停在最后已知
            return
        finally:#一定拆除
            自身.关闭()

    def 关闭(自身):
        '拆掉流并结束跟随者。重复调用是空操作'
        with 自身._锁:
            if 自身._已关闭:
                return
            自身._已关闭=True
            跟随者列表=list(自身._跟随者集合)
            自身._跟随者集合.clear()
        for 跟随者 in 跟随者列表:
            跟随者.结束()
        自身._关闭后(自身._泵完)#等泵线程结束


class 变更供给:
    '按会话和路径共享宿主工作区文件变更流'
    def __init__(自身,上下文:上下文):
        '上下文供 workspaceFiles 与 sessions'
        自身._上下文=上下文
        自身._会话表={}
        自身._关闭中={}#还在关闭的泵

    def 跟随(自身,会话标识:str,路径:str,信号:object)->跟随者:
        '调用时就登记，不是等到第一次拉取。先等就绪为真，再绑定 stat 的绝对路径'
        供给=自身._获取或建立供给(会话标识,路径)
        已离开=False#离开只跑一次
        跟随者对象=None#回调在赋值之后

        def 离开():
            '结束通知并从供给摘掉'
            nonlocal 已离开
            if 已离开:
                return
            已离开=True
            跟随者对象.结束()
            if 供给 is not None:
                供给.移除(跟随者对象)

        跟随者对象=跟随者(离开)
        供给.加入(跟随者对象)
        return 跟随者对象

    def 结算(自身):
        '等到仍在关闭的流都结束'
        for 完成 in list(自身._关闭中.values()):#当前这一批
            完成.wait()

    def _获取或建立供给(自身,会话标识:str,路径:str)->会话供给:
        '获取或建立这一会话和路径的供给'
        供给键=json.dumps([会话标识,路径],ensure_ascii=False,separators=(',',':'))#同一目标同一条
        现存供给=自身._会话表.get(供给键)
        if 现存供给 is not None:
            return 现存供给
        前任=自身._关闭中.get(供给键)#可能还在关

        def 关闭后(泵完:object):
            '从活表摘掉，后继要等泵结束'
            自身._会话表.pop(供给键,None)
            追踪=threading.Event()#后继等这个

            def 收尾():
                '泵结束就结清。还是自己才从关闭表删除'
                泵完.wait()
                if 自身._关闭中.get(供给键) is 追踪:
                    自身._关闭中.pop(供给键,None)
                追踪.set()

            自身._关闭中[供给键]=追踪
            threading.Thread(target=收尾, daemon=True).start()

        供给=会话供给(自身._上下文,会话标识,路径,前任,关闭后)
        自身._会话表[供给键]=供给#先入表，避免泵关闭时表里没有
        供给.启动泵()
        return 供给
