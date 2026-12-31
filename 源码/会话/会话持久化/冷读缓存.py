'有界共享的未发布 Session 冷读缓存：同一 id 的在途读取共享一次加载，就绪条目按 LRU 淘汰'
from __future__ import annotations
lazy from collections.abc import Callable as 可调用
lazy import threading#加载互斥与完成信号
lazy from dataclasses import dataclass as 数据类
lazy from ...基础设施.通用工具 import 重载运算符


@数据类(frozen=True)
class 检查视图:
    '一份不可变检查结果：会话头、继承切点、事件与事件状态。事件可能是活会话的只读视图，也可能是脱离后的元组'
    会话头:dict#落盘会话头属于线协议值
    继承事件数:int
    事件:object
    事件状态:str

    def 会话标识(自身)->object:
        '这份视图点名的会话身份'
        return 自身.会话头['id']

    def 事件条数(自身)->int:
        '视图里的事件条数'
        return len(自身.事件)

    def 转字典(自身)->dict:
        '交给后端调用方时按原键组回。事件在此处转回线值'
        return {'meta':自身.会话头,'inheritedEventCount':自身.继承事件数,
            'events':[事件.转字典() for 事件 in 自身.事件],'eventState':自身.事件状态}


@数据类(frozen=True)
class 冷读源:
    '一份已冷读并修复完的会话源。视图给检索与界面；会话是还没发表的 Session；修订用来判断缓存是否还对应磁盘上的当前代；关闭事件是补齐中断轮次时合成的事件'
    视图:检查视图
    会话:object
    修订:object
    撕裂标记:object=None#后端私有的物理损伤描述，协调器只判有无、原样回传
    关闭事件:tuple=()


class 冷读条目:
    '缓存里的一份冷读：加载中时 冷读源 为 None，完成后才有值'
    def __init__(自身,标识:str):
        '记下身份并准备完成信号'
        自身.标识=标识
        自身.完成=threading.Event()#加载线程放开等待方的信号
        自身.冷读源=None
        自身.错误=None
        自身.就绪=False

    def 等完成(自身):
        '阻塞到加载线程放开；已经放开则立刻返回'
        自身.完成.wait()

    def 收下源(自身,源:冷读源):
        '加载成功：收下源并置就绪'
        自身.冷读源=源
        自身.就绪=True

    def 收下错误(自身,错误:BaseException):
        '加载失败：留给等在外面的线程原样抛出'
        自身.错误=错误

    def 放开(自身):
        '无论成败都放开等待方'
        自身.完成.set()


class 会话冷读缓存:
    '每会话一份的冷读结果缓存，带 LRU 容量'
    def __init__(自身,容量:int):
        '记下 LRU 容量'
        自身.容量=容量
        自身.条目={}#id 到条目，插入序即 LRU 序
        自身._锁=threading.Lock()#建条目的互斥

    @重载运算符('in')
    def 有(自身,标识:str)->bool:
        '本缓存当前是否知道一个未发布身份'
        return 标识 in 自身.条目

    def 检查(自身,标识:str,加载:可调用)->冷读源:
        '取一份冷读源；同一 id 的在途读取共享同一次加载'
        条目=自身.获取或创建条目(标识,加载)
        条目.等完成()#等加载线程写完
        if 条目.错误 is not None:
            raise 条目.错误#原样抛出，连类型都不改
        if 自身.条目.get(标识) is 条目 and 条目.就绪:
            自身.触碰(条目)#命中就刷新 LRU
        return 条目.冷读源

    def 使失效(自身,标识:str):
        '耐久日志变了，丢弃它对应的冷读'
        条目=自身.条目.get(标识)
        if 条目 is not None:
            自身.摘掉(条目)

    def 丢弃就绪(自身,标识:str,期望:冷读源)->bool:
        '丢弃一份精确的陈旧冷读源。交回真表示它还在加载，调用方可以继续借用该视图'
        条目=自身.条目.get(标识)
        if 条目 is None or 条目.冷读源 is not 期望:
            return False
        if not 条目.就绪:
            return True#还在加载，不能丢
        自身.摘掉(条目)
        return False

    def 取走就绪(自身,标识:str)->冷读源|None:
        '取走一份就绪源并从缓存移除，供已经串行化的追加使用'
        条目=自身.条目.get(标识)
        if 条目 is None or not 条目.就绪:
            return None
        源=条目.冷读源
        自身.摘掉(条目)
        return 源

    def 获取或创建条目(自身,标识:str,加载:可调用)->冷读条目:
        '取或创建条目。第一个线程执行加载，后来的等完成事件'
        with 自身._锁:#同一 id 只能有一次加载
            既有条目=自身.条目.get(标识)
            if 既有条目 is not None:
                return 既有条目
            条目=冷读条目(标识)
            自身.条目[标识]=条目
        try:
            源=加载()
            if 自身.条目.get(标识) is 条目:
                条目.收下源(源)
                自身.触碰(条目)
        except BaseException as 错误:
            条目.收下错误(错误)
            自身.摘掉(条目)
        finally:
            条目.放开()#无论成败都放开等待方
        return 条目

    def 摘掉(自身,条目:冷读条目):
        '从缓存移除一个条目'
        if 自身.条目.get(条目.标识) is not 条目:
            return
        del 自身.条目[条目.标识]

    def 触碰(自身,条目:冷读条目):
        '把条目挪到 LRU 末尾，超容量时淘汰最旧的就绪条目'
        自身.条目.pop(条目.标识,None)
        自身.条目[条目.标识]=条目
        就绪数=sum(1 for 候选 in 自身.条目.values() if 候选.就绪)
        if 就绪数<=自身.容量:
            return
        for 键,候选 in 自身.条目.items():
            if 候选.就绪:
                del 自身.条目[键]
                return
