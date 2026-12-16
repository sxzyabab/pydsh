'ctx.directoryPicker：网页宿主让操作者选工作区目录。后端给出 native 或 browse，消费方按 kind 分支；未知 kind 藏起选择入口，而不是失败'
from ...依赖.cordis import 服务
from . import 类型,异常
from .类型 import 目录项,目录列表
from .异常 import 目录选择器错误,目录不可读,目录已存在,目录创建失败

__all__=[
    '目录选择器','默认',
    '目录选择器错误','目录不可读','目录已存在','目录创建失败',
    '目录项','目录列表',
    '类型','异常',
]

class 目录选择器(服务):
    '子类实现 capability()。一个上下文只能有一个，能力对象保持同一身份'
    def __init__(自身,上下文):
        '以 directoryPicker 名安装服务'
        super().__init__(上下文,'directoryPicker')

    def capability(自身):
        '返回带 kind 的稳定能力对象。未知 kind 藏起选择入口'
        raise NotImplementedError

default=目录选择器
