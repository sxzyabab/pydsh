'主机能不能把路径交给桌面，以及打开、显示位置、查询文件关联。'
from __future__ import annotations
lazy from collections.abc import Callable as 可调用
lazy from typing import TYPE_CHECKING as 仅类型检查
lazy from dataclasses import dataclass as 数据类
if 仅类型检查:
    from ...依赖.cordis import 上下文
    from ...api.会话控制器 import 会话控制器 as 会话控制器类

__all__=['桌面状态','桌面存储','在应用中打开路径控制器','桌面变了']

桌面变了='open-in-app/desktop/changed'#桌面可用性变化，桌面存储广播


@数据类
class 桌面状态:
    '桌面是否可用。None 表示还没问过'
    可用:object=None


class 桌面存储:
    '整页桌面可用性的唯一所有者。变化用 context 广播'
    事件名=桌面变了

    def __init__(自身,上下文:上下文):
        '状态就长在存储上'
        自身.上下文=上下文
        自身.状态=桌面状态()

    def 读快照(自身)->桌面状态:
        '当前可用性。两次变化之间是同一个对象'
        return 自身.状态


class 在应用中打开路径控制器:
    '整页一份桌面可用性，以及各处路径按钮共用的打开和揭示'
    def __init__(自身,上下文:上下文,会话控制器:会话控制器类):
        '记下会话控制器'
        自身.上下文=上下文
        自身.会话=会话控制器
        自身.存储=桌面存储(上下文)
        自身.加载中=None

    def 读桌面(自身)->object:
        '桌面可用性'
        return 自身.存储.读快照().可用

    def 订(自身,监听:可调用)->可调用:
        '桌面可用性变了就通知。广播不带载荷，这里折成无参回调'
        def 变化(*_忽略:object):
            监听()
        return 自身.上下文.监听(自身.存储.事件名,变化)

    def 加载(自身):
        '每个控制器只问一次桌面。失败发布不可用'
        if 自身.加载中 is not None:
            return
        自身.加载中=True
        自身.跑()

    def 打开路径(自身,路径:object,动作:str,应用:object=None)->str|None:
        '打开或显示位置。返回要宣告的失败种类，主机确认则是 None'
        if 动作=='reveal':
            请求={'path':路径,'action':动作}
        elif 应用 is None:
            请求={'path':路径}
        else:
            请求={'path':路径,'application':应用}
        成功=False
        try:
            自身.会话.打开工作区路径(请求,None)
            成功=True
        except Exception:
            成功=False
        if 成功:
            return None
        if 动作=='open':
            return 'openError'
        return 'revealError'

    def 查询应用(自身,路径:object,信号:object)->list|None:
        '刷新这个文件的系统关联。查询失败是 None，和空列表分开'
        try:
            return 自身.会话.工作区路径应用({'path':路径},信号)
        except Exception:
            return None

    def 跑(自身):
        '问主机能否把路径交给桌面。到不了就当成不能'
        可用=False
        try:
            可用=bool(自身.会话.能否打开工作区路径())
        except Exception:
            可用=False
        自身.存储.读快照().可用=可用
        自身.上下文.广播(自身.存储.事件名)
