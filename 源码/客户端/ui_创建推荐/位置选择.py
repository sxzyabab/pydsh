'个性化页面卡片的位置选择菜单'
from __future__ import annotations
lazy from collections.abc import Callable as 可调用
lazy from pywebbridge.元素 import div,span
lazy from ..ui_基础界面组件 import 按钮
lazy from ..ui_基础界面组件 import 摆位规格
lazy from ..ui_基础界面组件 import 描边图标集
lazy from .样式_卡片 import 样式模块,所有样式

__all__=['位置表','位置选择','样式模块','所有样式']

#标识、锚上的名字、菜单里的说明。标识是线协议里的槽名，界面文案跟着它走
位置表=(
    ('sidebar-right','右侧栏','在当前会话旁查看'),
    ('page','会话 Tab','与「对话」「轨迹」并列'),
    ('sidebar-left','全局页面','从左侧入口打开'),
    ('custom','自行撰写','描述你希望放在哪里'),
)


def 当前名称(值:object)->str:
    '当前位置的显示名'
    for 标识,名称,提示 in 位置表:
        if 标识==值:
            return 名称
    return '右侧栏'


class 位置选择(span):
    '锚与打开时的菜单列。展开状态归父级，这里只按这一轮的值造一棵描述'

    def __init__(自身,位置标识:object,禁用:bool,展开:bool,锚名:str,切换:可调用,选中:可调用):
        # 锚显示当前名称，展开且未禁用时才列菜单
        锚文=当前名称(位置标识)
        箭头=描边图标集.下箭头({'size':14})
        箭头.属性['data-dsh-css']=样式模块
        锚=按钮(
            子节点=[span({'data-dsh-css':样式模块},锚文),箭头],
            变体='outline',尺寸='sm',附加类='locationButton',禁用=禁用,
            无障碍名='添加到: '+锚文,
            额外属性={
                'aria-haspopup':'menu',
                'aria-expanded':'true' if 展开 and not 禁用 else 'false',
                'style':'anchor-name:'+锚名,
            },
            按下=切换,
        )
        块=[锚]
        if 展开 and not 禁用:
            行=[]
            for 标识,名称,提示 in 位置表:
                当前=标识==位置标识
                行.append(按钮(
                    子节点=[
                        span({'data-dsh-css':样式模块},名称),
                        span({'data-dsh-css':样式模块},提示),
                    ],
                    变体='ghost',尺寸='sm',
                    附加类='locationOption'+(' selected' if 当前 else ''),
                    额外属性={
                        'role':'menuitemradio',
                        'aria-checked':'true' if 当前 else 'false',
                    },
                    按下=计算选项回调(选中,标识),
                ))
            块.append(div({
                'class':'locationMenu',
                'data-dsh-css':样式模块,
                'role':'menu',
                'aria-label':'添加到',
            },*行,样式=摆位规格(间隙=4,边距=12).定位样式(锚名)))
        super().__init__({'class':'locationPicker','data-dsh-css':样式模块},*块)


def 计算选项回调(选中:可调用,标识:str)->可调用:
    '选这一项的点击回调'
    def 点击_选项(事件:object=None):
        '选这一项'
        选中(标识)
    return 点击_选项
