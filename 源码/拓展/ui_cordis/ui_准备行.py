'准备中的工具前缀：代码图标与扫光标题。参数到齐前不展开'
from __future__ import annotations
lazy from pywebbridge.元素 import div
lazy from ...客户端.ui_基础界面组件 import 闪烁文字
lazy from .ui_构件 import 代码图标,行图标座

__all__=['准备卡']


class 准备卡(div):
    '参数还没到时的工具前缀。不展开，标题按运行中闪烁'
    def __init__(自身,工具名:object,标题:str,样式模块:str):
        super().__init__(
            {
                'data-tool':工具名,
                'data-state':'preparing',
                'aria-label':'准备调用 Cordis 工具',
            },
            div({'data-dsh-css':样式模块,'class':'card'},
                div({'data-dsh-css':样式模块,'class':'row'},
                    行图标座(代码图标),
                    闪烁文字(标题,活动=True),
                ),
            ),
        )
