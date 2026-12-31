'同步 Client Context 解析器返回的通用调用拥有值'
from __future__ import annotations
lazy from collections.abc import Callable as 可调用
__all__=['协议拥有值','协议拥有值标记']

协议拥有值标记=sentinel('协议拥有值标记')#跨独立打包共享的身份哨兵；Python 无 Symbol.for，用模块单例

class 协议拥有值:
    '借用载荷与调用所有者幂等清理配对。带释放回调，不是值对象'
    def __init__(自身,值:object,释放:可调用):
        '记下载荷与释放回调'
        自身.值=值
        自身._释放=释放
        自身._活跃=True
        自身.标记=协议拥有值标记

    @classmethod
    def 构造(类,值:object,释放:可调用)->协议拥有值:
        '转移清理所有权，不增加另一份资源引用计数'
        return 类(值,释放)

    @staticmethod
    def 是否(值:object)->bool:
        '用共享标记识别调用拥有值'
        if not isinstance(值,协议拥有值):
            return False
        return 值.标记 is 协议拥有值标记

    def 拆除(自身):
        '幂等释放。第二次调用不再触碰释放回调'
        if not 自身._活跃:
            return
        自身._活跃=False
        自身._释放()

