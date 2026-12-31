'会话输入栏上方的朗读提示。只显示这一会话还没被看见的那一条'
from __future__ import annotations
lazy from pywebbridge.元素 import span
lazy from ...客户端.ui_基础界面组件 import 组件
lazy from ...客户端.ui_基础界面组件 import 吐司,吐司样式表
lazy from ...客户端.ui_基础界面组件 import 描边图标工具
lazy from .控件 import 警告路径
lazy from .状态 import 朗读变了,提示保持毫秒

__all__=['朗读提示']


class 朗读提示(组件):
    '一条提示一枚吐司。提示序号换代就换一条新的，看过之后退役'
    __样式表__=吐司样式表
    __监听事件__=(朗读变了,)
    必需份额=('会话标识','阅读器')

    def 读提示(自身)->dict|None:
        '这一场会话还没被看见的那条提示'
        return 自身.属性['阅读器'].读提示(自身.属性['会话标识'])

    def 子组件(自身)->tuple:
        '按序号换吐司。关掉吐司就把这一条退役，重挂后不会又冒出来'
        提示=自身.读提示()
        if 提示 is None:
            return ()
        阅读器=自身.属性['阅读器']
        序号=提示['序号']

        def 退役(_事件:object=None):
            '这一条已经让人看见了'
            阅读器.退役提示(序号)

        return (('提示'+str(序号),吐司,{
            'text':提示['文字'],
            'icon':描边图标工具.描边图标({},'0 0 16 16',list(警告路径)),
            'holdMs':提示保持毫秒,
            'onDone':退役,
        }),)

    def 渲染(自身)->object:
        '吐司的坑。根不占布局'
        提示=自身.读提示()
        if 提示 is None:
            return span({'style':'display:contents'})
        坑=自身.取坑('提示'+str(提示['序号']))
        if 坑 is None:
            return span({'style':'display:contents'})
        return span({'style':'display:contents'},坑)

    def 拆除(自身):
        '离开这一场会话：停掉它的朗读，并收掉它的提示'
        自身.属性['阅读器'].离开(自身.属性['会话标识'])
        super().拆除()
