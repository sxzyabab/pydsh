'无 React 的客户端工作区服务。命令直接返回解决后的值'
from __future__ import annotations
lazy from collections.abc import Callable as 可调用
lazy from functools import partial
lazy from typing import TYPE_CHECKING as 仅类型检查
lazy from ...依赖.cordis import 服务
lazy from .异常 import 工作区创建错误,工作区归档错误,工作区失败工具
if 仅类型检查:
    from ...依赖.cordis import 上下文

__all__=['工作区控制器']


class 成功值工具:
    '远程信封成功取值'
    @staticmethod
    def 取成功值(结果:dict,失败工厂:可调用)->object:
        '远程信封必须是成功；失败交给调用方给定的异常构造器'
        if not 结果['ok']:
            raise 失败工厂(结果['error'])
        return 结果['value']


class 工作区控制器(服务):
    '拥有工作区快照和只针对工作区的命令'

    def __init__(自身,上下文:上下文,模型:object):
        '以 workspaces 登记。list 就是模型的快照面'
        super().__init__(上下文,'workspaces')
        自身.模型=模型
        自身.list=模型

    def 创建工作区(自身,输入:dict)->object:
        '把已有路径登记为工作区。输入含 path。返回工作区视图'
        return 成功值工具.取成功值(自身.模型.创建工作区(输入),工作区创建错误)['workspace']

    def 初始化默认工作区(自身,信号:object=None)->object:
        '准备或复用默认工作区。不具备条件时返回空。失败按创建失败抛出'
        值=成功值工具.取成功值(自身.模型.初始化默认工作区(信号),工作区创建错误)
        return None if 值 is None else 值['workspace']

    def 重命名工作区(自身,工作区号:object,标题:str)->object:
        '重命名工作区。返回改名后的工作区视图'
        return 成功值工具.取成功值(自身.模型.重命名工作区(工作区号,标题),partial(工作区失败工具.命令错误,'rename'))['workspace']

    def 删除工作区(自身,工作区号:object):
        '删除一份工作区登记，不删除会话或文件'
        成功值工具.取成功值(自身.模型.删除工作区(工作区号),partial(工作区失败工具.命令错误,'delete'))

    def 插入工作区到前面(自身,工作区号:object,锚:object=None):
        '在宿主登记顺序里移动工作区。省略锚则追加到末尾'
        成功值工具.取成功值(自身.模型.插入工作区到前面(工作区号,锚),partial(工作区失败工具.命令错误,'reorder'))

    def 归档会话(自身,会话号:object,选项:dict|None=None):
        '从分组面归档会话。stopActivity 为真时宿主先停运行中的工作，否则仍在运行会拒绝'
        成功值工具.取成功值(自身.模型.归档会话(会话号,{} if 选项 is None else 选项),工作区归档错误)

    def 取消归档会话(自身,会话号:object):
        '把会话从归档列表里拿出来'
        成功值工具.取成功值(自身.模型.取消归档会话(会话号),partial(工作区失败工具.命令错误,'session unarchive'))

    def 钉住会话(自身,会话号:object):
        '把会话钉到未钉会话前面'
        成功值工具.取成功值(自身.模型.钉住会话(会话号),partial(工作区失败工具.命令错误,'session pin'))

    def 取消钉住会话(自身,会话号:object):
        '去掉会话的钉，不改已保存的会话顺序'
        成功值工具.取成功值(自身.模型.取消钉住会话(会话号),partial(工作区失败工具.命令错误,'session unpin'))

    def 插入会话到前面(自身,工作区号:object,会话号:object,锚:object=None)->object:
        '在一个工作区账本里移动会话。返回变更后的工作区视图'
        return 成功值工具.取成功值(自身.模型.插入会话到前面(工作区号,会话号,锚),partial(工作区失败工具.命令错误,'move'))['workspace']
