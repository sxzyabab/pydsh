import math,concurrent.futures
from time import monotonic as 单调时钟
from ...基础设施.通用工具 import 是否正有限数
from ..线程调度 import 排期
from .异常 import 超时原因,超时错误,超时参数非法,超时状态不允许
__all__=[
    '定时器延迟上限毫秒','超时原因','超时错误','超时参数非法','超时状态不允许',
    '断言定时器延迟','夹取超时','截止','空闲看门狗','取超时',
]

定时器延迟上限毫秒=2147483647#有符号 32 位整数最大值。本包以毫秒计超时，上限沿用这个值

def 断言定时器延迟(超时毫秒,参数名):
    '校验定时器延迟为正有限且不超过上限'
    if not 是否正有限数(超时毫秒) or 超时毫秒>定时器延迟上限毫秒:
        raise 超时参数非法(f'{参数名} 必须是不超过 {定时器延迟上限毫秒} 的正有限数')

def 夹取超时(请求超时毫秒,默认毫秒,上限毫秒,参数名='timeoutMs'):
    '给出的值必须为正有限。缺席用默认，再与上限取小。参数名默认 timeoutMs，是错误消息里的外部参数名，第一层例外，不改成中文'
    if 请求超时毫秒 is not None and (isinstance(请求超时毫秒,bool) or not isinstance(请求超时毫秒,(int,float)) or not math.isfinite(请求超时毫秒) or 请求超时毫秒<=0):
        raise 超时参数非法(f'{参数名} 必须是正有限数')
    return min(默认毫秒 if 请求超时毫秒 is None else 请求超时毫秒,上限毫秒)

class 到点句柄:
    '到点时可取出超时原因。未到点为空'
    def 取到点原因(自身):
        return None

class 直通截止(到点句柄):
    '不装定时器'
    def 释放(自身):
        return

    def __enter__(自身):
        return 自身

    def __exit__(自身,类型,值,栈):
        return False

class 融合截止(到点句柄):
    '到点记下超时原因。释放停掉定时器'
    def __init__(自身,超时毫秒,标签):
        '校验延迟后启动定时器'
        断言定时器延迟(超时毫秒,'截止超时毫秒')
        自身.到点原因值=超时原因(标签,超时毫秒)
        自身.是否到点=False
        自身._取消到点=排期(超时毫秒,自身._到期)

    def _到期(自身):
        自身.是否到点=True

    def 取到点原因(自身):
        if 自身.是否到点:
            return 自身.到点原因值
        return None

    def 释放(自身):
        '可以多次调用'
        自身._取消到点()

    def __enter__(自身):
        return 自身

    def __exit__(自身,类型,值,栈):
        '离开 with 时释放'
        自身.释放()
        return False

def 截止(超时毫秒,标签):
    '超时小于等于 0 不装定时器。到点只记超时'
    if 超时毫秒<=0:
        return 直通截止()
    return 融合截止(超时毫秒,标签)

class 空闲看门狗句柄(到点句柄):
    '只在等待迭代器下一步时计算空闲。消费方思考的时间不算空闲'
    def __init__(自身,超时毫秒,标签):
        断言定时器延迟(超时毫秒,'空闲看门狗超时毫秒')
        自身._超时毫秒=超时毫秒
        自身.到点原因值=超时原因(标签,超时毫秒)
        自身.是否到点=False
        自身.是否正在等待=False
        自身.是否已释放=False
        自身._线程池=None
        自身.在途读取=None
        自身._最后活动时刻=0.0

    def 取到点原因(自身):
        if 自身.是否到点:
            return 自身.到点原因值
        return None

    def 刷新活动时刻(自身):
        if 自身.是否正在等待:
            自身._最后活动时刻=单调时钟()

    def 取下一块(自身,迭代器):
        '等到下一块，或空闲到点抛出超时原因。返回 {"done":bool,"value":...}'
        if 自身.是否已释放:
            raise 超时状态不允许('空闲看门狗已释放')
        if 自身.是否正在等待:
            raise 超时状态不允许('空闲看门狗的取下一块仍在进行')
        自身.是否正在等待=True
        try:
            自身._最后活动时刻=单调时钟()
            if 自身._线程池 is None:
                自身._线程池=concurrent.futures.ThreadPoolExecutor(max_workers=1)
            自身.在途读取=自身._线程池.submit(next,迭代器)
            while not 自身.在途读取.done():
                预算=自身._超时毫秒/1000-(单调时钟()-自身._最后活动时刻)
                if 预算<=0:
                    if 自身.在途读取.done():
                        break
                    自身.是否到点=True
                    raise 自身.到点原因值
                concurrent.futures.wait([自身.在途读取],timeout=预算)#不用 result(timeout)。超时后 Future 仍在跑，等待期间无法响应刷新活动时刻去刷新预算
            try:
                值=自身.在途读取.result()
            except StopIteration:
                return {'done':True,'value':None}
            return {'done':False,'value':值}
        finally:
            自身.是否正在等待=False

    def 释放(自身):
        """取消尚未开始的 Future，再 shutdown(wait=False,cancel_futures=True)，然后返回 None。
        空闲到点之后，那一次正在进行的读取无法收回，因为 Python 线程不能被强杀。
        句柄此后不再代表它，收尾由底层流关闭或报错时发生。
        这不是当作已停止，超时已经在取下一块抛给调用方了"""
        自身.是否已释放=True
        if 自身.在途读取 is not None:
            自身.在途读取.cancel()
        if 自身._线程池 is not None:
            自身._线程池.shutdown(wait=False,cancel_futures=True)
        return None

def 空闲看门狗(超时毫秒,标签):
    '返回一个句柄。空闲到点由取下一块抛出超时原因'
    return 空闲看门狗句柄(超时毫秒,标签)

def 取超时(载体,标签=None):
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
