from __future__ import annotations
lazy from pywebbridge.元素 import button,div,text
lazy from ...ui_基础界面组件 import 描边图标集
lazy from ...ui_基础界面组件 import 菜单
lazy from ...ui_基础界面组件 import 组件
lazy from .样式_偏好行 import 样式模块,所有样式

__all__=['偏好行','所有样式']


class 偏好行(组件):
    '设置行：左侧标题说明，右侧选择钮与锚在它下面的菜单'
    __样式表__=所有样式

    def __init__(自身,属性:dict|None=None,**关键字参数:object):
        '只记开合'
        合并=dict(属性) if isinstance(属性,dict) else {}
        合并.update(关键字参数)
        super().__init__(合并)
        自身.开=False

    def 子组件(自身)->tuple:
        '菜单把选择钮收进自己的根当锚，位置跟着菜单根走'
        属性=自身.属性
        return (('菜单',菜单,{
            'open':自身.开,
            'anchor':自身.选择钮(属性),
            'items':属性.get('options'),
            'selectedId':属性.get('value'),
            'onSelect':自身.选中,
            'onClose':自身.关闭,
            'align':'end',
            'compact':True,
        }),)

    def 渲染(自身)->object:
        '左侧标题说明，右侧菜单根'
        属性=自身.属性
        子=[div({'class':'rowText','data-dsh-css':样式模块},
            div({'class':'title','data-dsh-css':样式模块},text(属性.get('title') or '')),
            div({'class':'desc','data-dsh-css':样式模块},text(属性.get('description') or '')),
        )]
        菜单坑=自身.取坑('菜单')
        if 菜单坑 != None:
            子.append(菜单坑)
        return div({'class':'row','data-dsh-css':样式模块},*子)

    def 选择钮(自身,属性:dict)->object:
        '右侧那颗带下箭头的选择钮。菜单把它收进自己的根'
        return button({
            'class':'selector',
            'data-dsh-css':样式模块,
            'type':'button',
            'aria-haspopup':'menu',
            'aria-expanded':'true' if 自身.开 else 'false',
            '被点击时':自身.切换,
        },
            text(属性.get('selectedLabel') or ''),
            描边图标集.下箭头({'class':'chevron','data-dsh-css':样式模块}))

    def 关闭(自身):
        '关掉菜单'
        自身.开=False
        自身.刷新()

    def 选中(自身,标识:object):
        '关菜单，再把新值交出去'
        自身.开=False
        自身.属性['onSelect'](标识)
        自身.刷新()

    def 切换(自身,事件:object=None):
        '点按钮开关菜单'
        自身.开=not 自身.开
        自身.刷新()
