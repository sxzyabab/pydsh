'不画页面。open 从关到开时打开一次选择器，结果交给 onPicked、onCancel 或 onError'
from __future__ import annotations

__all__=['原生目录流']

class 原生目录流:
    '不画页面。open 从关到开时打开一次选择器'
    def __init__(自身):
        '这一轮还没打开。卸下之前都算还挂着'
        自身.属性=None
        自身.这一轮已打开=False
        自身.还挂着=True

    def 卸下(自身):
        '卸下后，晚到的结果不再回调'
        自身.还挂着=False

    def __call__(自身,属性:dict):
        '记下最新属性。open 关上就允许下一轮再开'
        自身.属性=属性
        if not 属性['open']:
            自身.这一轮已打开=False
            return None
        if 自身.这一轮已打开:
            return None
        自身.这一轮已打开=True
        def 成功(路径:object):
            '字符串路径采纳。没有路径就是取消。已经卸下就丢掉'
            if not 自身.还挂着:
                return
            if 路径 is None:
                自身.属性['onCancel']()
                return
            自身.属性['onPicked'](路径)
        def 失败(原因:object):
            '异常用它的文字。其它对象优先用 message'
            if not 自身.还挂着:
                return
            if isinstance(原因,BaseException):
                消息=str(原因)
            else:
                候选=getattr(原因,'message',None)
                消息=候选 if isinstance(候选,str) else str(原因)
            自身.属性['onError'](消息)
        try:
            产出=属性['pick']()#当前线程直接拿到路径。取消是空
        except Exception as 原因:
            失败(原因)
            return None
        成功(产出)
        return None
