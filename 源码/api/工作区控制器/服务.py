'无 React 的客户端工作区服务。命令直接返回解决后的值'
from functools import partial
from ...依赖.cordis import 服务
from .异常 import 工作区创建错误,工作区归档错误,命令错误

__all__=['工作区控制器']


def 取成功值(结果,失败工厂):
    '远程信封必须是成功；失败交给调用方给定的异常构造器'
    if not 结果['ok']:
        raise 失败工厂(结果['error'])
    return 结果['value']


class 工作区控制器(服务):
    '拥有工作区快照和只针对工作区的命令'

    def __init__(自身,上下文,模型):
        '以 workspaces 登记。list 就是模型的快照面'
        super().__init__(上下文,'workspaces')
        自身.模型=模型
        自身.list=模型

    def create(自身,输入):
        '把已有路径登记为工作区。输入含 path。返回工作区视图'
        return 取成功值(自身.模型.create(输入),工作区创建错误)['workspace']

    def initializeDefault(自身,信号=None):
        '准备或复用默认工作区。不具备条件时返回空。失败按创建失败抛出'
        值=取成功值(自身.模型.initializeDefault(信号),工作区创建错误)
        return None if 值 is None else 值['workspace']

    def rename(自身,工作区号,标题):
        '重命名工作区。返回改名后的工作区视图'
        return 取成功值(自身.模型.rename(工作区号,标题),partial(命令错误,'rename'))['workspace']

    def delete(自身,工作区号):
        '删除一份工作区登记，不删除会话或文件'
        取成功值(自身.模型.delete(工作区号),partial(命令错误,'delete'))

    def insertBefore(自身,工作区号,锚=None):
        '在宿主登记顺序里移动工作区。省略锚则追加到末尾'
        取成功值(自身.模型.insertBefore(工作区号,锚),partial(命令错误,'reorder'))

    def archiveSession(自身,会话号,选项=None):
        '从分组面归档会话。stopActivity 为真时宿主先停运行中的工作，否则仍在运行会拒绝'
        取成功值(自身.模型.archiveSession(会话号,{} if 选项 is None else 选项),工作区归档错误)

    def unarchiveSession(自身,会话号):
        '把会话从归档列表里拿出来'
        取成功值(自身.模型.unarchiveSession(会话号),partial(命令错误,'session unarchive'))

    def pinSession(自身,会话号):
        '把会话钉到未钉会话前面'
        取成功值(自身.模型.pinSession(会话号),partial(命令错误,'session pin'))

    def unpinSession(自身,会话号):
        '去掉会话的钉，不改已保存的会话顺序'
        取成功值(自身.模型.unpinSession(会话号),partial(命令错误,'session unpin'))

    def insertSessionBefore(自身,工作区号,会话号,锚=None):
        '在一个工作区账本里移动会话。返回变更后的工作区视图'
        return 取成功值(自身.模型.insertSessionBefore(工作区号,会话号,锚),partial(命令错误,'move'))['workspace']
