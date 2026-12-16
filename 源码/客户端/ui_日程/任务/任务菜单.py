'任务页自己的下拉菜单。锚与列表同在根里，位置由 CSS 锚点算'
from pywebbridge.元素 import button,div,span
from ...ui_基础界面组件 import 图标勾描边常规
from ...ui_基础界面组件 import 摆位规格,摆位样式,新锚名
from ..样式_任务菜单 import 样式模块,所有样式

__all__=['任务菜单','样式模块','所有样式']

def 是分隔(项):
    '分组线'
    return isinstance(项,dict) and 项.get('type')=='separator'

def 是标题(项):
    '不可点的小标题'
    return isinstance(项,dict) and 项.get('type')=='label'


class 任务菜单(span):
    '锚点旁边的一列。锚是一份元素描述，锚名写在它自己的样式上'
    def __init__(自身,锚,打开,项列,列表类名=None,头=None,选中=None,onSelect=None,对齐='start'):
        '开合决定列表这一轮在不在，锚永远在。对齐是列表贴锚的哪一边'
        锚名=新锚名('任务菜单')
        锚.样式['锚点名称']=锚名
        子=[锚]
        if 打开 is True:
            子.append(自身.计算列表(锚名,对齐,列表类名,项列,头,选中,onSelect))
        super().__init__({'class':'root','data-dsh-css':样式模块},*子)

    def 计算列表(自身,锚名,对齐,列表类名,项列,头节点,选中,onSelect):
        '按条目画出列表'
        #有头节点时先占一行；分隔、小标题和可点项分三种铺进视口
        类名='list scrollable'
        if isinstance(列表类名,str) and 列表类名!='':
            类名=类名+' '+列表类名
        行=[]
        if 头节点 != None:
            行.append(div({
                'class':'header',
                'data-dsh-css':样式模块,
                'role':'presentation',
            },头节点))
        视口子=[]
        for 菜单条目 in 项列 or ():
            if 是分隔(菜单条目):
                视口子.append(div({
                    'class':'separator',
                    'data-dsh-css':样式模块,
                    'role':'separator',
                }))
                continue
            if 是标题(菜单条目):
                视口子.append(div({
                    'class':'label',
                    'data-dsh-css':样式模块,
                    'role':'presentation',
                },菜单条目.get('text') or ''))
                continue
            视口子.append(自身.计算一项(菜单条目,选中,onSelect))
        行.append(div({
            'class':'viewport',
            'data-dsh-css':样式模块,
            'role':'presentation',
        },*视口子))
        return div({
            'class':类名,
            'data-dsh-css':样式模块,
            'role':'menu',
        },*行,样式=摆位样式(摆位规格(对齐=对齐,间隙=4,边距=12),锚名))

    def 计算一项(自身,菜单条目,选中标识,onSelect):
        '一行可点项。选中与危险只是类名，勾在尾部'
        钮类='item'
        if 菜单条目.get('id')==选中标识:
            钮类=钮类+' selected'
        if 菜单条目.get('danger') is True:
            钮类=钮类+' danger'
        钮子=[]
        if 菜单条目.get('icon') != None:
            钮子.append(span({
                'class':'itemIcon',
                'data-dsh-css':样式模块,
            },菜单条目['icon']))
        标签=菜单条目.get('label')
        钮子.append(span({
            'class':'itemLabel',
            'data-dsh-css':样式模块,
        },'' if 标签 is None else str(标签)))
        if 菜单条目.get('id')==选中标识:
            钮子.append(图标勾描边常规({'class':'check'}))
        钮属性={
            'type':'button',
            'role':'menuitem',
            'class':钮类,
            'data-dsh-css':样式模块,
            '被点击时':自身.绑选中(onSelect,菜单条目.get('id')),
        }
        if 菜单条目.get('disabled') is True:
            钮属性['disabled']=''
        return div({'class':'itemWrap','data-dsh-css':样式模块},button(钮属性,*钮子))

    def 绑选中(自身,onSelect,标识):
        '每一行配一个只认自己标识的点击回调'
        def 点击_菜单项(事件=None):
            '选这一项。开合由业主在回调里改'
            if 事件 is not None:
                事件.stopPropagation()
            if callable(onSelect):
                onSelect(标识)
        return 点击_菜单项
