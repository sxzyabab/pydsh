'右栏任务页标签：时钟加存下的标题。目录还没有这一行时用任务详情'
from __future__ import annotations
lazy from pywebbridge.元素 import span,元素
lazy from ..任务.任务标签目标 import 任务标签解析
lazy from ..任务.任务管理图标 import 时钟图标
lazy from ..选择器.目录源 import 目录变了
lazy from ...ui_侧边栏_右侧 import 页签变了
lazy from ..样式_任务管理页 import 样式模块,所有样式
lazy from ...ui_基础界面组件 import 组件

__all__=['日程任务标签标题','样式模块','所有样式']


class 日程任务标签标题(组件):
    '时钟在前，后面是任务标题或任务详情'
    __样式表__=所有样式
    必需份额=('页签','目录源')
    __监听事件__=(页签变了,目录变了)#签或目录变了就刷新

    def 渲染(自身)->元素:
        '目录里有这条就用任务名，否则用任务详情。根不产生额外盒子'
        属性=自身.属性
        信息=属性['页签'].读()
        页=信息['tab']
        解析=任务标签解析.从页面(属性['sessionId'],页,属性['taskBindings'])
        记录=None
        if 解析.参数 is not None:
            记录=属性['目录源'].读快照().查记录(解析.参数.任务标识)
        字='任务详情' if 记录 is None else 记录.标题
        return span({'style':'display:contents','data-dsh-css':样式模块},
            时钟图标(16,'tabTitleIcon'),span({},字))
