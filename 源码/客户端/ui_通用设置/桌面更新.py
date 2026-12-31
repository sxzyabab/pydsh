'桌面更新的预加载订阅与打开动作。两侧栏共用同一份'
from __future__ import annotations
lazy from collections.abc import Callable as 可调用
lazy from dataclasses import dataclass as 数据类
lazy from typing import TYPE_CHECKING as 仅类型检查
if 仅类型检查:
    from ...依赖.cordis import 上下文

__all__=['桌面更新状态','桌面更新源','桌面更新变了']

桌面更新变了='ui-settings/desktop-update-changed'#桌面更新状态变化，组件按名字订阅

忙阶段=('checking','downloading','verifying','installing')


@数据类
class 桌面更新状态:
    '桌面更新的一份快照。呈现缺席时是 None'
    失败:bool=False
    打开中:bool=False
    呈现:object=None
    说明:object=None


class 桌面更新源:
    '两侧栏共用一份桌面预加载订阅'
    def __init__(自身,上下文:上下文,桥:object):
        '桥缺席就是普通浏览器。状态按同步结果收下'
        自身.上下文=上下文
        自身.桥=None
        自身.状态=桌面更新状态()
        自身.活=True
        自身.已收=False
        自身.退订=None
        if 桥 is not None:
            自身.接桥(桥)

    def 读快照(自身)->桌面更新状态:
        '当前快照。两次变化之间是同一个对象'
        return 自身.状态

    def 订(自身,监听:可调用)->可调用:
        '自己广播的这条事件。带载荷的广播在这里转成无参回调，只此一处'
        def 变化(*_忽略:object):
            '广播不带载荷，转成无参回调'
            监听()
        return 自身.上下文.监听(桌面更新变了,变化)

    def 记失败(自身,说明:str):
        '写下一次失败。桥已断时也记'
        自身.状态.失败=True
        自身.状态.说明=说明
        自身.上下文.广播(桌面更新变了)

    def 接桥(自身,桥:object):
        '页面挂上之后再订状态。框架先空着'
        if 桥 is None or 自身.桥 is not None:
            return
        自身.桥=桥

        def 收到(呈现:object):
            '推送盖过还没回来的首次 status，并清掉失败'
            if 自身.活 is False:
                return
            自身.已收=True
            自身.状态.呈现=呈现
            自身.状态.失败=False
            自身.状态.说明=None
            自身.上下文.广播(桌面更新变了)

        自身.退订=桥.subscribe(收到)
        try:
            呈现=桥.status()
        except Exception as 错误:
            if 自身.活 and 自身.已收 is False:
                自身.记失败(str(错误))
        else:
            if 自身.活 and 自身.已收 is False:
                自身.状态.呈现=呈现
                自身.上下文.广播(桌面更新变了)

    def 打开(自身):
        '点一次。正在检查、下载、校验、安装或已经在打开时，后来的点击并进去'
        if 自身.活 is False or 自身.桥 is None:
            return
        状态=自身.状态
        呈现=状态.呈现
        阶段=None
        if type(呈现) is dict and 'phase' in 呈现:
            阶段=呈现['phase']
        if 状态.打开中 or 阶段 in 忙阶段:
            return
        状态.打开中=True
        自身.上下文.广播(桌面更新变了)
        try:
            自身.桥.open()
        except Exception:
            if 自身.活:
                自身.状态.失败=True
                自身.上下文.广播(桌面更新变了)
        finally:
            if 自身.活:
                自身.状态.打开中=False
                自身.上下文.广播(桌面更新变了)

    def 拆除(自身):
        '拆掉订阅。之后到达的状态和动作结果都忽略'
        自身.活=False
        if 自身.退订 is not None:
            自身.退订()
            自身.退订=None
