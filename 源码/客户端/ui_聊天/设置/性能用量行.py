from __future__ import annotations
lazy from pywebbridge.元素 import span
lazy from ...ui_基础界面组件 import 组件
lazy from .偏好行 import 偏好行

__all__=['性能用量行']

性能用量变了='chat/performance-changed'#性能用量策略广播


class 性能用量行(组件):
    '性能与用量的详细程度'
    __样式表__=()
    必需份额=('性能用量',)
    __监听事件__=(性能用量变了,)#详细程度变化时换这一行

    def 子组件(自身)->tuple:
        '那一行偏好'
        属性=自身.属性
        模式=属性['性能用量'].读快照()
        选中文='详细' if 模式=='detailed' else '简洁'
        return (('行',偏好行,{
            'title':'性能与用量',
            'description':'选择性能与用量信息展示的详细程度',
            'value':模式,
            'selectedLabel':选中文,
            'options':[
                {'id':'compact','label':'简洁'},
                {'id':'detailed','label':'详细'},
            ],
            'onSelect':自身.选中,
        }),)

    def 渲染(自身)->object:
        '不占布局，只放那一行'
        return span({'style':'display:contents'},自身.取坑('行'))

    def 选中(自身,详细程度:object):
        '改详细程度'
        自身.属性['setPerformanceUsage'](详细程度)
