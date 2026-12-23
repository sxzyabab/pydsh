'同一实例上的图像变换不能超过给定并发'
from __future__ import annotations
from collections import deque as 双端队列
from collections.abc import Callable as 可调用
import threading
__all__=['压缩限流器']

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
