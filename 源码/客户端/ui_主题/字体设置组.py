'正文字号，展开后是三种字体以及代码、终端字号'
from __future__ import annotations
lazy from collections.abc import Callable as 可调用
lazy from pywebbridge.元素 import div
lazy from ..ui_基础界面组件 import 组件
lazy from .字号行 import 字号行
lazy from .字体族行 import 字体族行
lazy from .样式_字体设置组 import 样式模块,所有样式

__all__=['字体设置组','所有样式']


class 字体设置组(组件):
    '正文字号，展开后是三种字体以及代码、终端字号。每次新建都收起'
    __样式表__=所有样式
    必需份额=('字体','setFontFamily','setFontSize')

    def __init__(自身,属性:dict|None=None,**关键字参数:object):
        '只存本地展开态与区域标识'
        合并=dict(属性) if isinstance(属性,dict) else {}
        合并.update(关键字参数)
        super().__init__(合并)
        自身.展开=False
        自身.区域标识='font-settings-'+str(id(自身))

    def 字号材料(自身,角色:str,带展开:bool)->dict:
        '这一角色的字号份额'
        材料={
            '字体':自身.属性['字体'],
            'role':角色,
            'setFontSize':自身.绑设字号(角色),
        }
        if 带展开:
            材料['expander']={
                'open':自身.展开,
                'controls':自身.区域标识,
                'onToggle':自身.切换,
            }
        return 材料

    def 字体材料(自身,角色:str)->dict:
        '这一角色的字体列表份额'
        return {
            '字体':自身.属性['字体'],
            'role':角色,
            'setFontFamily':自身.绑设字体(角色),
        }

    def 绑设字号(自身,角色:str)->可调用:
        '按角色写入字号'
        def 设(像素:int):
            自身.属性['setFontSize'](角色,像素)
        return 设

    def 绑设字体(自身,角色:str)->可调用:
        '按角色写入字体列表'
        def 设(值:str):
            自身.属性['setFontFamily'](角色,值)
        return 设

    def 要展开的行(自身)->tuple:
        '展开后才出现的五行'
        return (
            ('text族',字体族行,自身.字体材料('text')),
            ('code族',字体族行,自身.字体材料('code')),
            ('code号',字号行,自身.字号材料('code',False)),
            ('terminal族',字体族行,自身.字体材料('terminal')),
            ('terminal号',字号行,自身.字号材料('terminal',False)),
        )

    def 子组件(自身)->tuple:
        '正文字号始终在。展开时才加其余行'
        标识='正文号' if 自身.展开 is False else '正文号展开'
        声明=[(标识,字号行,自身.字号材料('text',True))]
        if 自身.展开:
            for 行标识,类,材料 in 自身.要展开的行():
                声明.append((行标识,类,材料))
        return tuple(声明)

    def 渲染(自身)->object:
        '正文字号在前，展开时再接其余行'
        标识='正文号' if 自身.展开 is False else '正文号展开'
        列=[自身.取坑(标识)]
        if 自身.展开:
            扩展=[]
            for 行标识,_类,_材料 in 自身.要展开的行():
                扩展.append(自身.取坑(行标识))
            列.append(div({'id':自身.区域标识},*扩展))
        return div({'class':'group','data-dsh-css':样式模块},*列)

    def 切换(自身):
        '展开或收起其余字体'
        自身.展开=自身.展开 is False
        自身.刷新()
