'''进程内的超时句柄。截止只记到点，空闲看门狗只在等待迭代器下一步时计空闲'''
from __future__ import annotations
from collections.abc import Callable as 可调用
from dataclasses import dataclass as 数据类
from time import monotonic as 单调时钟
import concurrent.futures
from ...基础设施.通用工具 import 是否正有限数
from ..线程调度 import 线程调度器
from . import 异常
from .异常 import 超时原因,超时错误,超时参数非法,超时状态不允许

__all__=[
    '定时器延迟上限毫秒',
    '超时原因','超时错误','超时参数非法','超时状态不允许',
    '超时取值工具','到点句柄','空闲看门狗句柄',
    '夹取超时','取超时',
]

定时器延迟上限毫秒=2147483647#有符号 32 位整数最大值。平台会把超过它的定时延迟钳位，本包以毫秒计超时，上限沿用这个值


@数据类(frozen=True)
class 空闲预算:
    '一次空闲等待的预算与起点。剩余量按单调时钟推进，到点与否只由剩余量回答'
    超时毫秒:int|float
    起点秒:float

    def 剩余秒(自身,当前秒:float)->float:
        '离到点还剩多少秒。已过点为负，调用方据此决定等待多久'
        return 自身.超时毫秒/1000-(当前秒-自身.起点秒)

    def 是否到点(自身,当前秒:float)->bool:
        '预算是否已耗尽'
        return 自身.剩余秒(当前秒)<=0


class 到点句柄:
    '到点时可取出超时原因。未到点为空'
    @staticmethod
    def 校验延迟(超时毫秒:int|float,参数名:str):
        '子类构造时校验自己的延迟为正有限且不超过定时器上限，参数名进错误消息'
        if not 是否正有限数(超时毫秒) or 超时毫秒>定时器延迟上限毫秒:
            raise 超时参数非法(
                f'{参数名} 必须是不超过 {定时器延迟上限毫秒} 的正有限数')

    @staticmethod
    def 建立截止(超时毫秒:int|float,标签:str)->直通截止|融合截止:
        '超时小于等于 0 不装定时器，返回直通截止；否则装定时器，到点只记超时原因'
        if 超时毫秒<=0:
            return 直通截止()
        return 融合截止(超时毫秒,标签)

    def 取到点原因(自身):
        '基类永远未到点，恒为空'
        return None


class 直通截止(到点句柄):
    '不装定时器，取到点原因恒为空'
    def 释放(自身):
        '没有定时器可停，返回 None，不抛'
        return None

    def __enter__(自身)->直通截止:
        'with 入口交回自身'
        return 自身

    def __exit__(自身,类型:type|None,值:BaseException|None,栈:object|None)->bool:
        '离开 with 返回 False，不吞异常'
        return False


class 融合截止(到点句柄):
    '到点记下超时原因。释放停掉定时器'
    def __init__(自身,超时毫秒:int|float,标签:str):
        '校验延迟后启动定时器'
        到点句柄.校验延迟(超时毫秒,'截止超时毫秒')
        自身.到点原因值=超时原因(标签,超时毫秒)
        自身.是否到点=False
        自身.取消到点:可调用=线程调度器.排期(超时毫秒,自身.记到点)

    def 记到点(自身):
        '定时堆回调，只翻到点标志'
        自身.是否到点=True

    def 取到点原因(自身)->超时原因|None:
        '到点返回超时原因，未到点为空'
        if 自身.是否到点:
            return 自身.到点原因值
        return None

    def 释放(自身):
        '停掉定时器。可以多次调用，返回 None，不抛'
        自身.取消到点()

    def __enter__(自身)->融合截止:
        'with 入口交回自身'
        return 自身

    def __exit__(自身,类型:type|None,值:BaseException|None,栈:object|None)->bool:
        '离开 with 时释放，返回 False，不吞异常'
        自身.释放()
        return False


class 空闲看门狗句柄(到点句柄):
    '只在等待迭代器下一步时计算空闲。消费方思考的时间不算空闲'
    @staticmethod
    def 建立看门狗(超时毫秒:int|float,标签:str)->空闲看门狗句柄:
        '返回一个句柄。空闲到点由取下一块抛出超时原因'
        return 空闲看门狗句柄(超时毫秒,标签)

    def __init__(自身,超时毫秒:int|float,标签:str):
        '校验延迟后记下预算。线程池与在途读取推迟到第一次取下一块'
        到点句柄.校验延迟(超时毫秒,'空闲看门狗超时毫秒')
        自身.超时毫秒=超时毫秒
        自身.到点原因值=超时原因(标签,超时毫秒)
        自身.是否到点=False
        自身.是否正在等待=False
        自身.是否已释放=False
        自身.线程池=None
        自身.在途读取=None
        自身.最后活动秒=0.0

    def 取到点原因(自身)->超时原因|None:
        '空闲到点后返回超时原因，未到点为空'
        if 自身.是否到点:
            return 自身.到点原因值
        return None

    def 刷新活动时刻(自身):
        '正在等待下一块时把预算起点改成现在。不在等待时无动作'
        if 自身.是否正在等待:
            自身.最后活动秒=单调时钟()

    def 取下一块(自身,迭代器:object)->dict:
        '等到下一块，或空闲到点抛出超时原因。返回 {"done":bool,"value":...}'
        if 自身.是否已释放:
            raise 超时状态不允许('空闲看门狗已释放')
        if 自身.是否正在等待:
            raise 超时状态不允许('空闲看门狗的取下一块仍在进行')
        自身.是否正在等待=True
        try:
            #起点取这一次等待的开始时刻，此后由刷新活动时刻挪动
            自身.最后活动秒=单调时钟()
            if 自身.线程池 is None:
                自身.线程池=concurrent.futures.ThreadPoolExecutor(
                    max_workers=1)
            自身.在途读取=自身.线程池.submit(next,迭代器)
            #每一轮都按当前起点重算预算，所以刷新活动时刻能延长这一轮等待
            while not 自身.在途读取.done():
                当前秒=单调时钟()
                预算=空闲预算(自身.超时毫秒,自身.最后活动秒)
                if 预算.是否到点(当前秒):
                    if 自身.在途读取.done():
                        break
                    自身.是否到点=True
                    raise 自身.到点原因值
                #不用 result(timeout)：到点后 Future 仍在跑，只有轮询等待才能
                #在等待期间响应刷新活动时刻去重算预算
                concurrent.futures.wait(
                    [自身.在途读取],timeout=预算.剩余秒(当前秒))
            try:
                值=自身.在途读取.result()
            except StopIteration:
                return {'done':True,'value':None}
            return {'done':False,'value':值}
        finally:
            自身.是否正在等待=False

    def 释放(自身):
        '''取消尚未开始的读取，再关闭线程池，返回 None，不抛。
        空闲到点之后那一次正在进行的读取无法收回，因为 Python 线程不能被强杀；
        句柄此后不再代表它，收尾由底层流关闭或报错时发生。这不是把它当作已停止，
        超时已经在取下一块抛给调用方'''
        自身.是否已释放=True
        if 自身.在途读取 is not None:
            自身.在途读取.cancel()
        if 自身.线程池 is not None:
            自身.线程池.shutdown(wait=False,cancel_futures=True)
        return None


class 超时取值工具:
    '超时数值的纯操作：按默认与上限夹取，从异常或到点句柄上取出超时原因'
    @staticmethod
    def 夹取超时(请求超时毫秒:int|float|None,默认毫秒:int|float,
        上限毫秒:int|float,参数名:str='timeoutMs')->int|float:
        '请求值给出时必须是正有限数，缺席用默认，再与上限取小。参数名默认 timeoutMs，是错误消息里的外部参数名，第一层例外，不改中文'
        if 请求超时毫秒 is not None and not 是否正有限数(请求超时毫秒):
            raise 超时参数非法(f'{参数名} 必须是正有限数')
        return min(默认毫秒 if 请求超时毫秒 is None else 请求超时毫秒,上限毫秒)

    @staticmethod
    def 取超时原因(载体:object,标签:str|None=None)->超时原因|None:
        '从超时异常，或到点的截止与空闲看门狗上取出超时原因。给了标签就只认这只看门狗'
        if isinstance(载体,超时原因):
            原因=载体
        elif isinstance(载体,到点句柄):
            原因=载体.取到点原因()
        else:
            原因=None
        if not isinstance(原因,超时原因):
            return None
        if 标签 is None or 原因.标签==标签:
            return 原因
        return None

夹取超时=超时取值工具.夹取超时
取超时=超时取值工具.取超时原因

