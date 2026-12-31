from __future__ import annotations
lazy from pywebbridge.元素 import span
lazy from ...ui_基础界面组件 import 组件
lazy from .偏好行 import 偏好行

__all__=['链接打开行']

链接打开变了='chat/link-opening'#链接打开存储广播
页签变了='sidebar-right/tabs-changed'#右侧栏标签表广播


class 链接打开行(组件):
    '对话里网页链接的默认打开位置。内置浏览器没登记时这一行不出现'
    __样式表__=()
    必需份额=('链接打开','页签')
    __监听事件__=(链接打开变了,页签变了)#两个快照变化时换这一行

    def 子组件(自身)->tuple:
        '浏览器在时才有这一行'
        属性=自身.属性
        if 属性['页签'].取('browser') is None:
            return ()
        目的地=属性['链接打开'].读快照()
        侧栏=目的地=='sidebar'
        return (('行',偏好行,{
            'title':'网页链接默认打开方式',
            'description':'对话中网页链接的打开位置',
            'value':目的地,
            'selectedLabel':'应用内侧边栏' if 侧栏 else '默认浏览器',
            'options':[
                {'id':'sidebar','label':'应用内侧边栏'},
                {'id':'new-tab','label':'默认浏览器'},
            ],
            'onSelect':自身.选中,
        }),)

    def 渲染(自身)->object:
        '浏览器不在时留一个不占布局的空壳'
        坑=自身.取坑('行')
        if 坑 == None:
            return span({'style':'display:contents'})
        return span({'style':'display:contents'},坑)

    def 选中(自身,打开位置:object):
        '改默认打开位置'
        自身.属性['setLinkOpening'](打开位置)
