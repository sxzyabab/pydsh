'结构桩用的模型。一调用就拒绝，避免静默选中某个模型'
from __future__ import annotations

__all__=['模型桩']

class 模型桩:
    '当前模型和选择都不可用'
    def 当前(自身):
        '不支持读取当前模型'
        raise RuntimeError('此测试智能体不支持模型选择')

    def 选择(自身,*位置参数:object,**关键字参数:object):
        '不支持切换模型'
        raise RuntimeError('此测试智能体不支持模型选择')
