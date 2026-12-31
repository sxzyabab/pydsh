'停止或移除 Cordis 调用的一行'
from __future__ import annotations
lazy from pywebbridge.元素 import button,div,pre,span
lazy from ...客户端.ui_基础界面组件 import 组件
lazy from .卡片模型 import 动作卡,卡片工具
lazy from .ui_准备行 import 准备卡
lazy from .ui_构件 import 检视图标,分隔点,垃圾桶图标,停止图标,行图标座
lazy from .样式_运行行 import 样式模块,所有样式
lazy from ...客户端.ui_基础界面组件 import 文字闪烁所有样式

__all__=['动作行']


class 动作行(组件):
    '停止或移除调用的一行。准备中走前缀，落定后走卡片'
    __样式表__=(*所有样式,*文字闪烁所有样式)
    必需份额=('block','callId')

    def __init__(自身,属性:dict|None=None,**关键字参数:object):
        '只记份额，渲染要用的都从份额算'
        合并=dict(属性 if 属性 is not None else {})
        合并.update(关键字参数)
        super().__init__(合并)

    def 渲染(自身)->object:
        '准备中只画前缀，其余画卡片。标题、摘要与结果都从这一轮的卡片数据算'
        属性=自身.属性
        工具名=属性.get('toolName') or ''
        移除=属性.get('toolName')=='cordis_undefine'
        标题='移除 Cordis 插件' if 移除 else '停止 Cordis 插件'
        if 属性.get('phase')=='preparing':
            return 准备卡(工具名,标题,样式模块)
        调用块=属性['block']
        已落定='kind' in 调用块
        原文=卡片工具.参数原文(调用块,已落定)
        参数=卡片工具.解析参数(原文)
        状态=卡片工具.调用状态(调用块)
        输出=卡片工具.结果文本(调用块) if 已落定 else None
        插件=None
        if 参数 is not None:
            插件=卡片工具.串字段(参数,'pluginId')
            #有的调用把插件写在 id 上
            if 插件 is None:
                插件=卡片工具.串字段(参数,'id')
        卡片=动作卡(
            插件,
            输出,
            卡片工具.首行(输出) if 状态=='error' and 输出 is not None else None,
            状态,
        )
        摘要=卡片.错误摘要
        if 摘要 is None:
            摘要=卡片.插件标识 if 卡片.插件标识 is not None else 属性['callId']
        摘要类='error' if 卡片.错误摘要 is not None else 'summary'
        检视=属性.get('inspect')
        输出=None if 卡片.输出 is None else str(卡片.输出)
        行子=[
            行图标座(垃圾桶图标 if 移除 else 停止图标),
            span({'data-dsh-css':样式模块,'class':'title'},标题),
            分隔点(样式模块),
            span({'data-dsh-css':样式模块,'class':摘要类},str(摘要)),
        ]
        if 检视 is not None:
            行子.append(button({
                'data-dsh-css':样式模块,
                'class':'inspect',
                'type':'button',
                'aria-label':'查看',
                '被点击时':自身.点击_查看按钮,
            },检视图标))
        子节点=[div({'data-dsh-css':样式模块,'class':'row'},*行子)]
        if 输出 is not None:
            子节点.append(pre({'data-dsh-css':样式模块,'class':'output'},输出))
        return div({
            'data-dsh-css':样式模块,
            'class':'card',
            'data-tool':工具名,
            'data-state':卡片.状态,
        },*子节点)

    def 点击_查看按钮(自身,事件:object=None):
        '打开这一次调用的检查'
        回调=自身.属性.get('inspect')
        if 回调 is not None:
            回调()
