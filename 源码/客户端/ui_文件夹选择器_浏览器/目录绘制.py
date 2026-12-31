'''主卡与新建卡的界面描述片段。混入 目录浏览器。

这里只造描述树，不碰页面节点；两张卡的壳由组件本体持有，
壳里的子节点每轮按当前状态重造。
'''
from __future__ import annotations
lazy from collections.abc import Callable as 可调用
lazy from pywebbridge.元素 import button,div,h2,h3,input,p,span
lazy from .目录列举 import (
    主目录名,
    目录条目工具,
    目录列举工具,
    目录列举,
    目录条目,
)
lazy from .样式_目录浏览器 import 样式模块

__all__=['目录绘制']


################################ 形状 ################################

class 目录绘制:
    '遮罩、主卡与新建框的描述。混入 目录浏览器'

    def 画卡属性(自身)->dict:
        '主卡壳的属性。键按下时留在壳上，换子不会丢监听'
        return {
            'class':'dialog',
            'data-dsh-css':样式模块,
            'role':'dialog',
            'aria-modal':'true',
            'aria-label':'选择工作区目录',
            'tabindex':'-1',
            '键按下时':自身.范围按键,
        }

    def 画新建卡属性(自身)->dict:
        '新建卡壳的属性'
        return {
            'class':'dialog createDialog',
            'data-dsh-css':样式模块,
            'role':'dialog',
            'aria-modal':'true',
            'aria-label':'新建文件夹',
            'tabindex':'-1',
        }

    def 画卡子(自身)->list:
        '头、内容与脚。整棵按这一轮的目录状态重造'
        源=自身.当前源()
        打前缀=None
        if 源 is not None and 自身.编辑中():
            打前缀=目录列举工具.读草稿(源,自身.路径草稿,自身.已扫描).末段
        if 源 is None:
            屑=()
        else:
            屑=目录列举工具.展示面包屑(源,主目录名)
        return [自身.画头(屑),自身.画内容(打前缀),自身.画脚()]

    def 画新建根(自身,新建卡节点:object)->object:
        '新建框整层。遮罩是普通描述，卡片节点由组件本体持有'
        return div({
            'class':'createRoot',
            'data-dsh-css':样式模块,
        },div({
            'class':'mask',
            'data-dsh-css':样式模块,
            'aria-hidden':'true',
            '被点击时':自身.点击_创建遮罩,
        }),新建卡节点)

    def 画新建子(自身)->object:
        '新建卡正文：目标名、名称框、错误与两个按钮'
        目标名=自身.新建目标名()
        框属性={
            'class':'createInput',
            'data-dsh-css':样式模块,
            'value':自身.文件夹草稿,
            'aria-label':'文件夹名称',
            'placeholder':'未命名文件夹',
            'data-modal-autofocus':'',
            '输入中时':自身.改文件夹名,
            '键按下时':自身.文件夹键,
        }
        if 自身.创建中:
            框属性['disabled']=''
        子=[
            h3({
                'class':'createTitle',
                'data-dsh-css':样式模块,
            },'新建文件夹'),
            p({
                'class':'createIn',
                'data-dsh-css':样式模块,
            },f'在"{目标名}"中新建文件夹'),
            input(框属性),
        ]
        if 自身.创建错误 is not None:
            子.append(div({
                'class':'error',
                'role':'alert',
                'data-dsh-css':样式模块,
            },自身.创建错误))
        取消属性={
            'type':'button',
            'class':'outline',
            'data-dsh-css':样式模块,
            '被点击时':自身.点击_取消创建按钮,
        }
        if 自身.创建中:
            取消属性['disabled']=''
        不能建=自身.创建中 or 自身.文件夹草稿.strip()==''
        创建属性={
            'type':'button',
            'class':'primary',
            'data-dsh-css':样式模块,
            '被点击时':自身.确认创建,
        }
        if 不能建:
            创建属性['disabled']=''
        子.append(div({
            'class':'createActions',
            'data-dsh-css':样式模块,
        },button(取消属性,'取消'),button(创建属性,'创建')))
        return div({
            'class':'createBody',
            'data-dsh-css':样式模块,
        },*子)

    ################################ 卡片片段 ################################

    def 主人忙(自身)->bool:
        '业主正在采纳，或新建框开着：外面的控件一律让开'
        if 自身.规格.忙碌 or 自身.文件夹草稿 is not None:
            return True
        return False

    def 编辑中(自身)->bool:
        '路径草稿在，面包屑条换成输入框'
        return 自身.路径草稿 is not None

    def 画头(自身,屑:tuple)->object:
        '标题与面包屑条。编辑时条里换成路径框'
        if 自身.编辑中():
            条=[自身.画路径框()]
        else:
            条=自身.画面包屑(屑)
        return div({
            'class':'header',
            'data-dsh-css':样式模块,
        },h2({
            'class':'title',
            'data-dsh-css':样式模块,
        },'选择工作区目录'),div({
            'class':'crumbBar',
            'data-dsh-css':样式模块,
        },*条))

    def 画面包屑(自身,屑:tuple)->list:
        '面包屑轨迹与右侧编辑区'
        座列=[]
        序=0
        for 项 in 屑:
            钮属性={
                'type':'button',
                'class':'crumb',
                'data-dsh-css':样式模块,
                '被点击时':自身.点击_路径层(项.路径),
            }
            if 自身.主人忙():
                钮属性['disabled']=''
            座子=[]
            if 序>0:
                座子.append(span({
                    'class':'crumbChevron',
                    'aria-hidden':'true',
                    'data-dsh-css':样式模块,
                }))
            座子.append(button(钮属性,项.名称))
            座列.append(span({
                'class':'crumbSeat',
                'data-dsh-css':样式模块,
            },*座子))
            序+=1
        区属性={
            'type':'button',
            'class':'crumbEditZone',
            'data-dsh-css':样式模块,
            'aria-label':'编辑路径',
            'title':'编辑路径',
            '被点击时':自身.点击_路径编辑,
        }
        if 自身.主人忙():
            区属性['disabled']=''
        轨=span({
            'class':'crumbTrail',
            'role':'navigation',
            'data-dsh-css':样式模块,
        },*座列)
        区=button(区属性,span({
            'class':'crumbEditGlyph',
            'aria-hidden':'true',
            'data-dsh-css':样式模块,
        }))
        return [轨,区]

    def 画路径框(自身)->object:
        '路径框。草稿的每次修改都从这里读回'
        框属性={
            'class':'pathInput',
            'data-dsh-css':样式模块,
            'value':自身.路径草稿,
            'aria-label':'编辑路径',
            '输入中时':自身.改路径,
            '键按下时':自身.路径键,
        }
        if 自身.主人忙():
            框属性['disabled']=''
        return input(框属性)

    def 画内容(自身,打前缀:str|None)->object:
        '米勒行，以及它下面的加载、截断与失败三行'
        行子=[]
        if 自身.左层 is not None:
            过滤=打前缀 if 自身.右层 is None else None
            行子.append(自身.画层(自身.左层,自身.选中,过滤,自身.点击_条目,'data-浏览器左列'))
        if 自身.选中 is not None:
            行子.append(span({
                'class':'divider',
                'data-dsh-css':样式模块,
            }))
        if 自身.选中 is not None and 自身.右层 is not None:
            行子.append(自身.画层(自身.右层,None,打前缀,自身.点击_目录,'data-浏览器右列'))
        内容子=[div({
            'class':'millerRow',
            'data-dsh-css':样式模块,
        },*行子)]
        if 自身.加载中 and 自身.慢扫描:
            内容子.append(div({
                'class':'status loadingFloat',
                'role':'status',
                'data-dsh-css':样式模块,
            },'加载中…'))
        左截=自身.左层 is not None and 自身.左层.截断 is True
        右截=自身.右层 is not None and 自身.右层.截断 is True
        if 左截 or 右截:
            内容子.append(div({
                'class':'status',
                'role':'status',
                'data-dsh-css':样式模块,
            },'文件夹过多，仅显示开头部分。'))
        if 自身.错误 is not None:
            内容子.append(div({
                'class':'error',
                'role':'alert',
                'data-dsh-css':样式模块,
            },自身.错误))
        return div({
            'class':'content',
            'data-dsh-css':样式模块,
        },*内容子)

    def 画层(自身,层:目录列举,选中:目录条目|None,过滤前缀:str|None,选中回调:可调用,列标记:str)->object:
        '一列文件夹。整列描述一次建成，行的点击回调随描述挂好'
        针='' if 过滤前缀 is None else 过滤前缀.lower()
        收窄=False
        if 针!='':
            for 条目 in 层.条目:
                if 目录条目工具.可显示(条目,自身.显示隐藏,针):
                    if 条目.名称.lower().startswith(针):
                        收窄=True
                        break
        行列表=[]
        for 条目 in 层.条目:
            if 选中 is not None and 条目.路径==选中.路径:
                行列表.append(自身.画行(条目,True,选中回调))
                continue
            if 收窄:
                if 目录条目工具.可显示(条目,自身.显示隐藏,针):
                    if 条目.名称.lower().startswith(针):
                        行列表.append(自身.画行(条目,False,选中回调))
                continue
            if 目录条目工具.可显示(条目,自身.显示隐藏,''):
                行列表.append(自身.画行(条目,False,选中回调))
        列属性={
            'class':'column',
            'role':'list',
            'data-dsh-css':样式模块,
        }
        列属性[列标记]=''
        return div(列属性,*行列表)

    def 画行(自身,条目:目录条目,选中:bool,选中回调:可调用)->object:
        '一行文件夹。选中行带 aria-current，编辑中按下不抢焦点'
        钮属性={
            'type':'button',
            'class':'row rowSelected' if 选中 else 'row',
            'data-dsh-css':样式模块,
            '被点击时':自身.点击_行(条目,选中回调),
        }
        if 选中:
            钮属性['aria-current']='true'
        if 自身.主人忙():
            钮属性['disabled']=''
        if 自身.编辑中():
            钮属性['鼠标按下时']=自身.留焦点
        图类='rowIconSelected' if 选中 else 'rowIcon'
        return span({
            'class':'rowSeat',
            'role':'listitem',
            'data-dsh-css':样式模块,
        },button(钮属性,span({
            'class':图类,
            'aria-hidden':'true',
            'data-dsh-css':样式模块,
        }),span({
            'class':'rowName',
            'data-dsh-css':样式模块,
        },条目.名称),span({
            'class':'rowChevron',
            'aria-hidden':'true',
            'data-dsh-css':样式模块,
        })))

    def 画脚(自身)->object:
        '新建、隐藏开关、取消、打开'
        不能新建=自身.左层 is None or 自身.加载中
        if 自身.主人忙() or 自身.编辑中():
            不能新建=True
        新建属性={
            'type':'button',
            'class':'outline',
            'data-dsh-css':样式模块,
            '被点击时':自身.点击_新建文件夹按钮,
        }
        if 不能新建:
            新建属性['disabled']=''
        隐类='showHiddenToggle showHiddenToggleActive'
        if 自身.显示隐藏 is not True:
            隐类='showHiddenToggle'
        隐属性={
            'type':'button',
            'class':隐类,
            'data-dsh-css':样式模块,
            'aria-pressed':'true' if 自身.显示隐藏 else 'false',
            '被点击时':自身.点击_隐藏开关,
        }
        if 自身.主人忙():
            隐属性['disabled']=''
        if 自身.编辑中():
            隐属性['鼠标按下时']=自身.留焦点
        隐文='✓ 显示隐藏文件'
        if 自身.显示隐藏 is not True:
            隐文='显示隐藏文件'
        取消属性={
            'type':'button',
            'class':'outline footerAction',
            'data-dsh-css':样式模块,
            '被点击时':自身.点击_取消按钮,
        }
        if 自身.主人忙():
            取消属性['disabled']=''
        不能打开=自身.目标路径() is None or 自身.加载中
        if 自身.主人忙() or 自身.编辑中():
            不能打开=True
        打开属性={
            'type':'button',
            'class':'primary footerAction',
            'data-dsh-css':样式模块,
            '被点击时':自身.点击_打开按钮,
        }
        if 不能打开:
            打开属性['disabled']=''
        return div({
            'class':'footerBar',
            'data-dsh-css':样式模块,
        },button(新建属性,'新建文件夹'),button(隐属性,隐文),span({
            'class':'footerGap',
            'data-dsh-css':样式模块,
        }),button(取消属性,'取消'),button(打开属性,'打开'))
