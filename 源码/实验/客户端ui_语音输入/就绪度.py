'所有语音界面共用的一份宿主就绪镜像'
from __future__ import annotations
from collections.abc import Callable as 可调用
from typing import TYPE_CHECKING as 仅类型检查
import threading#就绪流在后台读，登记不卡住
from dataclasses import dataclass as 数据类

__all__=['就绪状态','就绪度存储','观察就绪度','就绪变了']
就绪变了='voice-input/readiness-changed'#就绪度存储一次写入广播一次
if 仅类型检查:
    from ...依赖.cordis import 上下文


@数据类
class 就绪状态:
    '宿主目录、连接与传输错误分开'
    目录:object=None
    已连接:bool=False
    错误:str|None=None


class 就绪度存储:
    '所有语音界面共用的一份就绪。写入后广播 voice-input/readiness-changed'
    def __init__(自身,上下文:上下文):
        '状态就长在存储上'
        自身.上下文=上下文
        自身.状态=就绪状态()

    def 读快照(自身)->就绪状态:
        '当前就绪。两次变化之间是同一个对象'
        return 自身.状态

    def 连接(自身,目录:object):
        '连上并清掉上一次的错误'
        自身.状态.目录=目录
        自身.状态.已连接=True
        自身.状态.错误=None
        自身.上下文.广播(就绪变了)

    def 失败(自身,错误:object):
        '跟随失败只记下错误，不改写宿主目录'
        自身.状态.已连接=False
        自身.状态.错误=str(错误)
        自身.上下文.广播(就绪变了)


def 观察就绪度(上下文:上下文,存储:就绪度存储)->可调用:
    '每个客户端插件订阅一次，与页面和会话无关。返回拆除函数'
    已拆除={'值':False}#拆除后不再改写错误
    控制器=threading.Event()#跟随寿命

    def 观察():
        '逐项写入目录'
        #读到拆除或终端失败为止
        try:
            for 目录项 in 上下文.speechController.跟随():
                if 已拆除['值']:
                    return
                存储.连接(目录项)
        except Exception as 错误:
            #还没拆除才把终端失败写进就绪
            if 已拆除['值'] is False:
                存储.失败(错误)

    观察线程=threading.Thread(target=观察)
    观察线程.start()

    def 拆除():
        '停流并等观察线程结束'
        已拆除['值']=True#先挡住失败回调
        控制器.set()#永久停止
        观察线程.join()#等这一轮结束

    return 拆除
