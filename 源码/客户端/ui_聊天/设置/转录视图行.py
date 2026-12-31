from __future__ import annotations
lazy from pywebbridge.元素 import div
lazy from ...ui_基础界面组件 import 组件
lazy from ..聊天设置 import 转录视图模式表
lazy from ..呈现策略 import 折叠时机表
lazy from .偏好行 import 偏好行

__all__=['转录视图行']

转录变了='chat/transcript-changed'#转录视图策略广播

展示标签=frozendict({
    'compact':'简洁',
    'standard':'标准',
    'detailed':'详细',
    'verbose':'完全展开',
})
收起标签=frozendict({
    'completion':'回答结束后',
    'next-input':'下次有新消息时',
})


class 转录视图行(组件):
    '工作步骤展示和收起时机。两份选择各自一行'
    __样式表__=()
    必需份额=('转录',)
    __监听事件__=(转录变了,)#两份快照变化时换这两行

    def 子组件(自身)->tuple:
        '展示行与收起行。标签用中文表原文'
        属性=自身.属性
        模式=属性['转录'].读模式()
        时机=属性['转录'].读折叠时机()
        展示选项=[]
        for 标识 in 转录视图模式表:
            展示选项.append({'id':标识,'label':展示标签[标识]})
        收起选项=[]
        for 标识 in 折叠时机表:
            收起选项.append({'id':标识,'label':收起标签[标识]})
        return (
            ('展示行',偏好行,{
                'title':'工作步骤展示',
                'description':'选择希望看到多少工具调用细节',
                'value':模式,
                'selectedLabel':展示标签[模式],
                'options':展示选项,
                'onSelect':自身.选展示,
            }),
            ('收起行',偏好行,{
                'title':'工作步骤收起时机',
                'description':'选择何时自动收起工作步骤',
                'value':时机,
                'selectedLabel':收起标签[时机],
                'options':收起选项,
                'onSelect':自身.选收起,
            }),
        )

    def 渲染(自身)->object:
        '两行外壳，每行一颗坑'
        子=[]
        for 标识 in ('展示行','收起行'):
            坑=自身.取坑(标识)
            if 坑 != None:
                子.append(坑)
        return div({},*子)

    def 选展示(自身,展示档:object):
        '改工作步骤展示档'
        自身.属性['setTranscriptView'](展示档)

    def 选收起(自身,收起时机:object):
        '改收起时机'
        自身.属性['setCollapseTiming'](收起时机)
