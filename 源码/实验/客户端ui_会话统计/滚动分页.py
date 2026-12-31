'统计页签的分页滚动：贴顶加载与“加载更早”'
from __future__ import annotations
lazy from collections.abc import Callable as 可调用
__all__=['加载阈值','滚动分页']

加载阈值=64


class 滚动分页:
    '靠近顶部再要一页。滚动位置归零是这一轮认下的代价'
    def __init__(自身,属性:dict,刷新:可调用,读轮次:可调用):
        '属性提供页面能力与加载函数，读轮次返回当前已画的轮次'
        自身.属性=属性
        自身.刷新=刷新
        自身.读轮次=读轮次
        自身.正在加载=False
        自身.已耗尽=False
        自身.加载失败=False

    def 滚动时(自身,事件:object):
        '靠近顶部就再要一页'
        目标=None if 事件 is None else 事件.currentTarget
        if 目标 == None:
            return
        if (目标.scrollTop or 0)>加载阈值:
            return
        自身.开始加载()

    def 点击_更早按钮(自身,事件:object|None=None):
        '点按钮再要一页'
        自身.开始加载()

    def 开始加载(自身)->bool:
        '已经在拉、没有轮次或没有加载函数时不动'
        轮次=自身.读轮次()
        if 自身.正在加载 or 自身.已耗尽 or len(轮次)==0:
            return False
        加载=自身.属性.get('loadOlder')
        if not callable(加载):
            return False
        自身.正在加载=True
        自身.加载失败=False
        try:
            结果=加载()#grew、exhausted 或 retry
        except Exception:
            自身.正在加载=False
            自身.加载失败=True
            自身.刷新()
            return True
        if 结果=='exhausted':
            自身.已耗尽=True
        自身.正在加载=False
        自身.刷新()
        return True
