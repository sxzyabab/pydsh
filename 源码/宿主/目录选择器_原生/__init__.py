'目录选择缝的原生后端：在宿主屏幕上打开一次系统目录框'
from ..目录选择器 import 目录选择器
from .原生选择 import 选原生目录
from . import (
    原生选择,
    异常,
)

__all__=['原生目录选择器','选原生目录','原生选择','异常']

class 原生能力:
    'kind 为 native。同一个服务始终交出这一个对象'
    kind='native'

    def pick(自身,信号,钩子=None):
        '打开一次系统目录框，取消返回 None。钩子是选择钩子'
        return 选原生目录(信号,钩子)

class 原生目录选择器(目录选择器):
    '能力对象在服务存活期间保持同一身份'
    def __init__(自身,上下文,配置=None):
        '登记 directoryPicker。加载器传入的配置这里不读'
        super().__init__(上下文)
        自身.原生能力=原生能力()

    def capability(自身):
        '返回稳定的 native 能力对象'
        return 自身.原生能力

default=原生目录选择器
