'设置触发器与设置面板：侧栏设置按钮与 shell.overlay 上的设置对话框'
from __future__ import annotations
lazy from collections.abc import Callable as 可调用
lazy from dataclasses import dataclass as 数据类
lazy from pywebbridge.元素 import button,div,nav,span
lazy from ..ui_基础界面组件 import (
    具名图标,
    描边图标集,
)
lazy from ..ui_基础界面组件 import 组件
lazy from ..ui_槽位 import 登记表工具
lazy from .样式_设置根 import 样式模块,所有样式

触发器标签='设置'

#组件订阅的事实名。设置壳存储广播，设置面板靠它开合
壳变了='ui-settings/shell-changed'


################################ 设置触发器 ################################

@数据类(frozen=True)
class 设置触发器规格:
    '侧栏触发器这一轮要显示的所有东西'
    是否宽栏:bool
    打开:bool
    快捷键:tuple
    快捷读法:object


class 设置触发器(组件):
    '侧栏底部的设置按钮，内容槽 settings.trigger 的节点进它里面'
    __样式表__=所有样式
    必需份额=('wide','打开','renderSlot')
    __监听事件__=(壳变了,)#设置开合一变，展开态跟着换

    def 渲染(自身)->object:
        '按钮的类、无障碍名、展开态与点击回调。内容槽节点原样放进按钮'
        属性=自身.属性
        快捷键=()
        快捷键值=属性.get('快捷键')
        if type(快捷键值) in (list,tuple):
            快捷键=tuple(快捷键值)
        读法=属性.get('快捷读法')
        规格=设置触发器规格(
            是否宽栏=属性['wide'] is True,
            打开=属性['打开'] is True,
            快捷键=快捷键,
            快捷读法=读法,
        )
        类名='trigger'
        if 规格.是否宽栏 is False:
            类名='trigger rail'
        表={
            'type':'button',
            'class':类名,
            'data-dsh-css':样式模块,
            'aria-label':触发器标签,
            'aria-haspopup':'dialog',
            'aria-expanded':'true' if 规格.打开 else 'false',
            '被点击时':自身.点击_打开按钮,
        }
        if 规格.快捷读法 is not None:
            表['aria-keyshortcuts']=规格.快捷读法
        槽=自身.属性['renderSlot']('settings.trigger',{'wide':规格.是否宽栏})
        if 槽 is None:
            return button(表)
        return button(表,槽)

    def 点击_打开按钮(自身,_事件:object=None):
        '打开设置'
        自身.属性['openSettings']()


################################ 设置面板 ################################

@数据类(frozen=True)
class 分区序项:
    '排序用的分区标识、登记顺序和标签'
    标识:object
    顺序:object
    标签:object


@数据类(frozen=True)
class 设置分区:
    '设置导航里的一节'
    标识:object
    标签:object


@数据类(frozen=True)
class 设置面板规格:
    '设置对话框这一轮要显示的所有东西'
    打开:bool
    行表:tuple
    活动分区标识:object
    选择分区:object
    关闭面板:object
    页眉:object
    动作:object
    关闭名:object
    选项:object


class 设置面板规格工具:
    '设置面板份额的读取'

    @staticmethod
    def 读设置面板规格(属性:dict)->设置面板规格:
        '''外部份额与四个槽出口只在这里读一次。
        壳存储 的快照里 打开 只有 True 才算打开，活动分区标识 缺席为 None。
        activeId 不在行里时落到第一行，没有行时是 None。
        onSelect 与 onClose 缺失时是 None；槽出口缺席时是 None。
        settings.section 只画选中的那一节，别的节不出现在这一轮。
        '''
        壳状态=属性['壳存储'].读快照()
        打开=壳状态.打开 is True
        行表=[]
        for 条目 in 属性['槽位'].读条目('settings.section'):
            选项=条目['options']
            标识=选项.get('id')
            if 标识 is None:
                标识=''
            序=选项.get('order')
            if 序 is None:
                序=0
            标签=登记表工具.解析槽标签(选项.get('label'))
            if 标签 is None:
                标签=''
            行表.append(分区序项(标识=标识,顺序=序,标签=标签))
        def 按序(行:分区序项)->object:
            '分区按登记顺序升序'
            return 行.顺序
        行表.sort(key=按序)
        行表=tuple(设置分区(标识=行.标识,标签=行.标签) for 行 in 行表)
        活动=壳状态.活动分区标识
        在表=False
        for 行 in 行表:
            if 行.标识==活动:
                在表=True
                break
        if 在表 is False:
            if len(行表)>0:
                活动=行表[0].标识
            else:
                活动=None
        关闭=属性['壳存储'].关闭
        页眉=属性['renderSlot']('settings.header',{})
        动作=属性['renderSlot']('settings.action',{})
        #页眉、动作、关闭名每次现读。没有选中分区时不读分区槽
        闭名=属性['renderSlot']('settings.close',{})
        选项=None
        if 活动 is not None:
            选项=属性['renderSlot']('settings.section',{'close':关闭},{'only':活动})
        return 设置面板规格(
            打开=打开,
            行表=行表,
            活动分区标识=活动,
            选择分区=属性['壳存储'].选择分区,
            关闭面板=关闭,
            页眉=页眉,
            动作=动作,
            关闭名=闭名,
            选项=选项,
        )


class 设置面板(组件):
    '盖住视口的设置对话框。遮罩与关闭钮都关；Escape 不再处理'
    __样式表__=所有样式
    __监听事件__=(壳变了,)
    必需份额=('壳存储','槽位','renderSlot')

    def __init__(自身,属性:dict):
        '标题标识按实例生成，aria-labelledby 跨轮不变'
        super().__init__(属性)
        自身.标题标识='settings-title-'+str(id(自身))

    def 渲染(自身)->object:
        '关着交一个不占布局的空壳；开着是遮罩与面板'
        规格=设置面板规格工具.读设置面板规格(自身.属性)
        if 规格.打开 is not True:
            return span({'style':'display:contents'})
        题属性={
            'class':'navTitle',
            'data-dsh-css':样式模块,
            'id':自身.标题标识,
            'tabindex':'-1',
        }
        #没有活动分区时，标题拿走模态的初始焦点
        if 规格.活动分区标识 is None:
            题属性['data-modal-autofocus']=''
        题子=[]
        if 规格.页眉 is not None:
            题子.append(规格.页眉)
        题=div(题属性,*题子)
        导航=nav({'class':'nav','data-dsh-css':样式模块},题,
            div({
                'class':'navList',
                'data-dsh-css':样式模块,
                'data-settings-nav':'',
            },*自身.计算导航(规格)))
        动作子=[]
        if 规格.动作 is not None:
            动作子.append(规格.动作)
        动作区=div({'class':'actions','data-dsh-css':样式模块},*动作子)
        关子=[描边图标集.关闭描边({'size':14})]
        if 规格.关闭名 is not None:
            关子.append(span({
                'class':'hiddenLabel',
                'data-dsh-css':样式模块,
            },规格.关闭名))
        关=button({
            'type':'button',
            'class':'close',
            'data-dsh-css':样式模块,
            '被点击时':自身.关闭,
        },*关子)
        头=div({'class':'header','data-dsh-css':样式模块},动作区,关)
        选项子=[]
        if 规格.选项 is not None:
            选项子.append(规格.选项)
        选项=div({
            'class':'options',
            'data-dsh-css':样式模块,
            'data-settings-options':'',
        },*选项子)
        内容=div({'class':'content','data-dsh-css':样式模块},头,选项)
        面板=div({
            'class':'panel',
            'data-dsh-css':样式模块,
            'tabindex':'-1',
            'data-shortcut-modal':'settings',
            'role':'dialog',
            'aria-modal':'true',
            'aria-labelledby':自身.标题标识,
            'data-settings-panel':'',
        },导航,内容)
        遮罩=div({
            'class':'mask',
            'data-dsh-css':样式模块,
            'aria-hidden':'true',
            '被点击时':自身.关闭,
        })
        return div({
            'class':'overlay',
            'data-dsh-css':样式模块,
            'role':'presentation',
        },遮罩,面板)

    def 计算导航(自身,规格:设置面板规格)->list:
        '导航单元。选中单元的类和无障碍属性都写在这一轮的描述里'
        单元=[]
        for 行 in 规格.行表:
            标识=行.标识
            活动=标识==规格.活动分区标识
            类名='navCell active' if 活动 else 'navCell'
            钮属性={
                'type':'button',
                'class':类名,
                'data-dsh-css':样式模块,
                'data-nav-cell':'',
                '被点击时':自身.选中(标识),
            }
            if 活动:
                钮属性['aria-current']='true'
                钮属性['data-modal-autofocus']=''
            单元.append(button(钮属性,自身.导航图标(标识),
                span({
                    'class':'navLabel',
                    'data-dsh-css':样式模块,
                },行.标签)))
        return 单元

    def 导航图标(自身,标识:object)->object:
        '按分区标识选图标。认不出的分区用设置齿轮'
        if 标识=='account':
            图=具名图标.用户16({'size':16})
        elif 标识=='models':
            图=具名图标.数据16({'size':16})
        elif 标识=='agent-presets':
            图=具名图标.智能体预设16({'size':16})
        elif 标识=='plugins':
            图=具名图标.个性化16({'size':16})
        elif 标识=='archived-sessions':
            图=具名图标.归档20({'size':16})
        else:
            图=具名图标.设置16({'size':16})
        return span({'class':'navIcon','data-dsh-css':样式模块},图)

    def 选中(自身,标识:object)->可调用:
        '选中这一节'
        def 点击_设置项(_事件:object=None):
            '交给壳存储'
            设置面板规格工具.读设置面板规格(自身.属性).选择分区(标识)
        return 点击_设置项

    def 关闭(自身,_事件:object=None):
        '点关闭'
        设置面板规格工具.读设置面板规格(自身.属性).关闭面板()
