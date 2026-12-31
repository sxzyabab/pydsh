'可调整高度的原始数据面板。高度比例留在这份面板上'
from __future__ import annotations
lazy from pywebbridge.元素 import button,div,pre,span
lazy from ....客户端.ui_基础界面组件 import 组件
lazy from ..样式_检查器 import 样式模块,所有样式

__all__=['检查器详情']

序号=0


class 检查器详情工具:
    '详情面板高度百分比夹取'
    @staticmethod
    def 夹百分比(百分比:int|float)->int|float:
        '高度停在 15% 到 80% 之间'
        if 百分比<15:
            return 15
        if 百分比>80:
            return 80
        return 百分比


class 检查器详情(组件):
    '分隔条、标题栏和原文或子树'
    __样式表__=所有样式

    def __init__(自身,属性:dict|None=None,**关键字参数:object):
        '只存高度比例'
        合并=dict(属性 if 属性 is not None else {})
        合并.update(关键字参数)
        super().__init__(合并)
        自身.百分比=40
        global 序号
        序号=序号+1
        自身.编号='session-inspector-details-'+str(序号)

    def 子组件(自身)->tuple:
        '对象树或 JSON 树由渲染器安放。树类缺席时没有子树'
        树类=自身.属性.get('树类')
        if 树类 is None:
            return ()
        return (('树',树类,自身.属性.get('树份额') or {}),)

    def 渲染(自身)->object:
        '分隔条、标题栏和原文或子树一次写完'
        #高度用方向键，范围与夹百分比相同
        分隔=div({
            'class':'detailsResize',
            'data-dsh-css':样式模块,
            'role':'separator',
            'tabindex':'0',
            'aria-orientation':'horizontal',
            'aria-controls':自身.编号,
            'aria-label':'调整原始数据面板高度',
            'aria-valuemin':'15',
            'aria-valuemax':'80',
            'aria-valuenow':str(round(自身.百分比)),
            '键按下时':自身.按键,
        })
        标题栏=div({'class':'toolbar','data-dsh-css':样式模块},
            span({},'原始数据'),
            button({'type':'button','被点击时':自身.点击_关闭按钮},'关闭'),
        )
        #有树坑就画对象树，否则把原文放进 pre
        树坑=自身.取坑('树')
        树子=[]
        导航条=自身.属性.get('导航条')
        if 导航条 is not None:
            树子.append(导航条)
        if 树坑 is not None:
            树子.append(树坑)
        if len(树子)>0:
            内容=div({'class':'objectDetails','data-dsh-css':样式模块},*树子)
        else:
            原文属性={}
            if 自身.属性.get('failed') is True:
                原文属性['role']='alert'
            内容=pre(原文属性,自身.属性.get('text') or '')
        return div({
            'class':'details',
            'data-dsh-css':样式模块,
            'id':自身.编号,
            'style':{'flex-basis':str(自身.百分比)+'%'},
        },分隔,标题栏,内容)

    def 按键(自身,事件:object):
        '上下方向键微调，Home 和 End 到两端'
        if 事件.key=='ArrowUp':
            自身.百分比=检查器详情工具.夹百分比(自身.百分比+5)
        elif 事件.key=='ArrowDown':
            自身.百分比=检查器详情工具.夹百分比(自身.百分比-5)
        elif 事件.key=='Home':
            自身.百分比=15
        elif 事件.key=='End':
            自身.百分比=80
        else:
            return
        事件.preventDefault()
        自身.刷新()

    def 点击_关闭按钮(自身,事件:object):
        '关掉详情'
        自身.属性['close']()
