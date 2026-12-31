'工作区命令的登记，以及命令与浏览区共用的打开请求'
from __future__ import annotations
lazy from typing import TYPE_CHECKING as 仅类型检查
lazy from dataclasses import dataclass as 数据类
if 仅类型检查:
    from ...依赖.cordis import 上下文
    from ...内核.会话 import 会话存储

__all__=['工作区快捷状态','工作区快捷控制','快捷控制变了']

快捷控制变了='workspace/shortcuts-changed'#工作区快捷控制每次写入后广播


@数据类
class 工作区快捷状态:
    '命令和浏览区共用的打开请求。搜索只增，添加在目录忙时不响'
    搜索请求:int=0#搜索请求次数
    添加请求:bool=False#要打开添加
    目录忙:bool=False#目录交互进行中
    改名目标:object=None#要改名的会话


class 工作区快捷控制:
    '打开请求与目录忙的写入。变化用 context 广播'
    def __init__(自身,上下文:上下文):
        '初始没有请求，目录不忙'
        自身.上下文=上下文
        自身.状态=工作区快捷状态()

    def 读快照(自身)->工作区快捷状态:
        '当前请求。两次变化之间是同一个对象'
        return 自身.状态

    def 搜索(自身):
        '再请求一次搜索'
        自身.状态.搜索请求=自身.状态.搜索请求+1
        自身.上下文.广播(快捷控制变了)

    def 添加(自身):
        '目录不忙时请求添加工作区'
        if 自身.状态.目录忙:
            return
        自身.状态.添加请求=True
        自身.上下文.广播(快捷控制变了)

    def 关闭添加(自身):
        '用掉添加请求'
        自身.状态.添加请求=False
        自身.上下文.广播(快捷控制变了)

    def 设目录忙(自身,忙:bool):
        '目录交互是否占着表面。同一状态不重复广播，否则首画时的上报会回环刷新'
        if 自身.状态.目录忙 is 忙:
            return
        自身.状态.目录忙=忙
        自身.上下文.广播(快捷控制变了)

    def 改名(自身,会话号:object,当前标题:str):
        '打开改名，带上当前标题'
        自身.状态.改名目标={'sessionId':会话号,'currentTitle':当前标题}
        自身.上下文.广播(快捷控制变了)

    def 关闭改名(自身):
        '用掉改名请求'
        自身.状态.改名目标=None
        自身.上下文.广播(快捷控制变了)


class 快捷场面工具:
    '快捷键解析时读取主视图会话'

    @staticmethod
    def 主视图会话(会话面:会话存储)->dict|None:
        '主视图留着的那一条会话'
        for 行 in 会话面.list.取快照()['byId'].values():
            保留=行.get('retainedBy') or {}
            主=保留.get('mainView')
            if 主 is not None and 主>0:
                return 行
        return None
