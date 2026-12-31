'一个角色的字号：标题、说明、步进和 px'
from __future__ import annotations
lazy from pywebbridge.元素 import button,div,span,text
lazy from ..ui_基础界面组件 import 具名图标
lazy from ..ui_基础界面组件 import 组件
lazy from .主题设置 import 字号规格
lazy from .样式_字号行 import 样式模块,所有样式

__all__=['字号行','所有样式','字体设置变了']

字体设置变了='ui-theme/font-changed'#由 装配.字体存储 同步后广播


class 字号行(组件):
    '一个角色的字号：标题、说明、步进和 px'
    __样式表__=所有样式
    必需份额=('字体','role','setFontSize')
    __监听事件__=(字体设置变了,)

    def 当前字号(自身)->int:
        '该角色已持久化的字号'
        角色=自身.属性['role']
        return 自身.属性['字体'].读快照().字号表[角色]

    def 渲染(自身)->object:
        '左侧标题说明，右侧步进与单位'
        角色=自身.属性['role']
        字号=自身.当前字号()
        规格=字号规格[角色]
        if 角色=='code':
            标题='代码字号'
            说明='用于代码块、行内代码与工具输出'
            增大标签='增大代码字号'
            减小标签='减小代码字号'
        elif 角色=='terminal':
            标题='终端字号'
            说明='用于侧栏终端'
            增大标签='增大终端字号'
            减小标签='减小终端字号'
        else:
            标题='字号大小'
            说明='仅影响会话内容的字号'
            增大标签='增大字号'
            减小标签='减小字号'
        控子=[
            div(
                {'class':'stepper','data-dsh-css':样式模块},
                span({'class':'value','data-dsh-css':样式模块},text(str(字号))),
                span(
                    {'class':'arrows','data-dsh-css':样式模块},
                    button({
                        'type':'button',
                        'class':'arrow',
                        'data-dsh-css':样式模块,
                        'aria-label':增大标签,
                        'disabled':True if 字号>=规格.最大 else None,
                        '被点击时':自身.加大,
                    },具名图标.上chevron14({'size':9})),
                    button({
                        'type':'button',
                        'class':'arrow',
                        'data-dsh-css':样式模块,
                        'aria-label':减小标签,
                        'disabled':True if 字号<=规格.最小 else None,
                        '被点击时':自身.减小,
                    },具名图标.下chevron14({'size':9})),
                ),
            ),
            span({'class':'unit','data-dsh-css':样式模块},'px'),
        ]
        展开=自身.属性.get('expander')
        if 展开 is not None:
            控子.append(button({
                'type':'button',
                'class':'expander',
                'data-dsh-css':样式模块,
                'aria-label':'更多字体设置',
                'title':'更多字体设置',
                'aria-expanded':'true' if 展开.get('open') is True else 'false',
                'aria-controls':展开.get('controls') or '',
                '被点击时':自身.点击_展开按钮,
            },具名图标.下chevron14({'size':12})))
        return div({'class':'row','data-dsh-css':样式模块},
            div(
                {'class':'rowText','data-dsh-css':样式模块},
                div({'class':'title','data-dsh-css':样式模块},标题),
                div({'class':'desc','data-dsh-css':样式模块},说明),
            ),
            div({'class':'control','data-dsh-css':样式模块},*控子),
        )

    def 加大(自身,_事件:object=None):
        '加一像素'
        自身.属性['setFontSize'](自身.当前字号()+1)

    def 减小(自身,_事件:object=None):
        '减一像素'
        自身.属性['setFontSize'](自身.当前字号()-1)

    def 点击_展开按钮(自身,_事件:object=None):
        '展开或收起其余字体'
        展开=自身.属性.get('expander')
        if isinstance(展开,dict) and 展开.get('onToggle') is not None:
            展开['onToggle']()
