'有界共享的未发布 Session 冷读缓存：同一 id 的在途读取共享一次加载，就绪条目按 LRU 淘汰'
import threading
from dataclasses import dataclass as 数据类,field


@数据类
class 冷读条目:
    '缓存里的一份冷读。加载中时 冷读源 为 None，完成后才有值'
    标识:str
    完成:threading.Event=field(default_factory=threading.Event)
    冷读源:object=None
    错误:BaseException|None=None
    就绪:bool=False


@数据类(frozen=True)
class 冷读源:
    '一份已冷读并修复完的会话源。视图、会话、修订和关闭事件给检索、回放与代次判断。'
    视图:dict
    会话:object
    修订:object
    长度:int
    撕裂标记:object=None#后端私有的物理损伤描述，协调器只判有无、原样回传
    关闭事件:tuple=()


class 会话冷读缓存:
    '每会话一份的冷读结果缓存，带 LRU 容量'

    def __init__(自身,容量):
        '记下 LRU 容量'
        自身.容量=容量
        自身.条目={}#id 到条目，插入序即 LRU 序
        自身._锁=threading.Lock()#建条目的互斥

    def 有(自身,标识):
        '本缓存当前是否知道一个未发布身份'
        return 标识 in 自身.条目

    def 检查(自身,标识,加载,信号=None):
        '取一份冷读源；同一 id 的在途读取共享同一次加载'
        条目=自身.获取或创建条目(标识,加载)
        条目.完成.wait()#等加载线程写完
        if 条目.错误 is not None:
            raise 条目.错误#原样抛出，连类型都不改
        if 自身.条目.get(标识) is 条目 and 条目.就绪:
            自身.触碰(条目)#命中就刷新 LRU
        return 条目.冷读源

    def 使失效(自身,标识):
        '耐久日志变了，丢弃它对应的冷读'
        条目=自身.条目.get(标识)
        if 条目 is not None:
            自身.摘掉(条目)

    def 丢弃就绪(自身,标识,期望):
        '丢弃一份精确的陈旧冷读源。返回 missing / retained / discarded'
        条目=自身.条目.get(标识)
        if 条目 is None or 条目.冷读源 is not 期望:
            return 'missing'
        if not 条目.就绪:
            return 'retained'#还在加载，不能丢
        自身.摘掉(条目)
        return 'discarded'

    def 取走就绪(自身,标识):
        '取走一份就绪源并从缓存移除，供已经串行化的追加使用'
        条目=自身.条目.get(标识)
        if 条目 is None or not 条目.就绪:
            return None
        源=条目.冷读源
        自身.摘掉(条目)
        return 源

    def 获取或创建条目(自身,标识,加载):
        '取或创建条目。第一个线程执行加载，后来的等完成事件'
        with 自身._锁:#同一 id 只能有一次加载
            既有条目=自身.条目.get(标识)
            if 既有条目 is not None:
                return 既有条目
            条目=冷读条目(标识)
            自身.条目[标识]=条目
        try:
            条目.冷读源=加载()
            if 自身.条目.get(标识) is 条目:
                自身.标就绪(条目)
        except BaseException as 错误:
            条目.错误=错误#留给等在外面的线程
            自身.摘掉(条目)
        finally:
            条目.完成.set()#无论成败都放开等待方
        return 条目

    def 标就绪(自身,条目):
        '标就绪并刷新 LRU'
        if 自身.条目.get(条目.标识) is not 条目:
            return
        条目.就绪=True
        自身.触碰(条目)

    def 摘掉(自身,条目):
        '从缓存移除一个条目'
        if 自身.条目.get(条目.标识) is not 条目:
            return
        del 自身.条目[条目.标识]

    def 触碰(自身,条目):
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
