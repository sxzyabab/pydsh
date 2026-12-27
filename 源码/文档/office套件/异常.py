'''套件失败。消息里写明哪个操作失败以及原因，类别沿用上游错误分类。'''
from __future__ import annotations
__all__=['套件错误']

class 套件错误(RuntimeError):
    '文档转换、渲染或重算失败'
    def __init__(自身,消息:str,原因:object=None,类别:str='failed'):
        super().__init__(消息)
        自身.类别=类别
        if isinstance(原因,BaseException):
            自身.__cause__=原因
