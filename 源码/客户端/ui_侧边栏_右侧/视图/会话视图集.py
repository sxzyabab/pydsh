'选中的会话和还要留着的后台视图'
from __future__ import annotations
lazy from collections.abc import Callable as 可调用
lazy from typing import TYPE_CHECKING as 仅类型检查
lazy from ..异常 import 右侧侧栏错误
lazy from .会话视图 import 侧栏会话视图
if 仅类型检查:
    from ....依赖.cordis import 上下文
    from ....内核.会话 import 会话存储

__all__=['侧栏会话视图集','视图变了']

视图变了='sidebar-right/views'#侧栏会话视图集广播


class 侧栏会话视图集:
    '前台会话和还留着正文的后台视图。插件关掉时全部释放'

    def __init__(自身,上下文:上下文,会话面:会话存储):
        '先是空名单'
        自身.上下文=上下文
        自身.会话面=会话面
        自身.源=()
        自身.视图={}
        自身.按引用={}
        自身.已选=None
        自身.已关=False

    def 读(自身)->tuple:
        '当前视图名单'
        return 自身.源

    def 订(自身,监听:可调用)->object:
        '视图名单变了就通知。广播不带载荷，监听不收参数'
        return 自身.上下文.监听(视图变了,监听)

    def 选择(自身,会话标识:str|None):
        '换前台。后台里还有正文的视图先留着'
        if 自身.已关 or 自身.已选==会话标识:
            return
        自身.已选=会话标识
        if 会话标识 is not None and 会话标识 not in 自身.视图:
            def 拆除时(已拆:侧栏会话视图):
                '从引用索引摘掉'
                if 已拆.引用 in 自身.按引用:
                    del 自身.按引用[已拆.引用]

            def 标签释放时(已放:侧栏会话视图):
                '正文松手后再看要不要退役'
                自身._修剪(已放)

            视图=侧栏会话视图(会话标识,自身.会话面,拆除时,标签释放时,自身.上下文)
            自身.视图[会话标识]=视图
            自身.按引用[视图.引用]=视图
        for 视图 in list(自身.视图.values()):
            自身._修剪(视图)
        自身._发布()

    def 挂载(自身,引用:object)->可调用:
        '绑定一棵已经提交的根'
        视图=自身.按引用.get(引用)
        if 视图 is None:
            if 自身.已关:
                def 空卸():
                    '插件已经关了'
                    return None
                return 空卸
            raise 右侧侧栏错误('侧栏会话视图引用已不再由本处持有')
        return 视图.挂载()

    def 拆除(自身):
        '全部释放，不等页面卸载'
        自身.已关=True
        自身.视图.clear()
        if 自身.源!=():
            自身.源=()
            自身.上下文.广播(视图变了)
        for 视图 in list(自身.按引用.values()):
            视图.拆除()

    def _修剪(自身,视图:侧栏会话视图):
        '不是前台、也没有保留正文，就撤出'
        if 视图.会话标识==自身.已选 or 视图.有保留标签 or 自身.视图.get(视图.会话标识) is not 视图:
            return
        del 自身.视图[视图.会话标识]
        自身._发布()
        视图.退役()

    def _发布(自身):
        '按会话标识排序后交给根'
        表=list(自身.视图.values())
        def 按会话(视图:侧栏会话视图)->str:
            '排序键'
            return 视图.会话标识
        表.sort(key=按会话)
        行=[]
        for 视图 in 表:
            行.append({
                'sessionId':视图.会话标识,
                'reference':视图.引用,
                'selected':视图.会话标识==自身.已选,
                'retainTab':视图.保留标签,
            })
        下一=tuple(行)
        if 下一==自身.源:
            return
        自身.源=下一
        自身.上下文.广播(视图变了)
