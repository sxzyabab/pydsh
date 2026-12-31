'本包用到的两个并发原语：变换限流与同键请求去重'
from __future__ import annotations
lazy from collections import deque as 双端队列
lazy from collections.abc import Callable as 可调用
lazy from concurrent.futures import Future as 未来结果
lazy import threading
__all__=['压缩限流器','共享请求']

class 压缩限流器:
    '同步压缩工作的先入先出限流'
    def __init__(自身,并发度:int):
        '并发度是同时进行的变换数'
        自身.并发度=并发度
        自身.活跃=0
        自身.等待=双端队列()
        自身.锁=threading.Lock()

    def 运行(自身,任务:可调用)->object:
        '有空槽就立刻做，否则排到队尾。做完把槽让给下一个'
        完成=threading.Event()
        结果=None
        错误=None
        def 启动():
            '占到槽之后才执行任务'
            nonlocal 结果,错误
            try:
                结果=任务()
            except Exception as 捕获:
                错误=捕获
            finally:
                with 自身.锁:
                    自身.活跃-=1
                    if len(自身.等待)>0:
                        自身.活跃+=1
                        自身.等待.popleft()()
                完成.set()
        def 入队启动():
            '轮到这一位时再开线程'
            threading.Thread(target=启动,daemon=True).start()
        with 自身.锁:
            if 自身.活跃<自身.并发度:
                自身.活跃+=1
                threading.Thread(target=启动,daemon=True).start()
            else:
                自身.等待.append(入队启动)
        完成.wait()
        if 错误 is not None:
            raise 错误
        return 结果

class 共享请求:
    '同一变体键上的并发请求去重'
    def __init__(自身,启动:可调用):
        '在后台线程跑启动函数，把结果或错误交给等待者'
        自身.未来=未来结果()
        def 执行共享启动():
            try:
                自身.未来.set_result(启动())
            except BaseException as 错误:
                自身.未来.set_exception(错误)
        threading.Thread(target=执行共享启动,daemon=True).start()

    def 等待(自身)->object:
        '等到共享请求结束。有错误就原样抛出'
        return 自身.未来.result()
