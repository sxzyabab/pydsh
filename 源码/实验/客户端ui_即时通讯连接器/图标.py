'侧栏入口图标：纸飞机。平台标记用短名字标，上游的飞鸟与企鹅矢量不迁'
from __future__ import annotations
lazy from pywebbridge.元素 import span
lazy from pywebbridge.元素.SVG import path,svg
lazy from ...客户端.ui_基础界面组件 import 组件
lazy from .样式_绑定页 import 样式模块

__all__=['图标工具','绑定入口图标']


class 图标工具:
    '平台字标等界面小图标的构造'

    @staticmethod
    def 平台字标(平台:str,附加类:str|None=None)->object:
        '一枚平台字标。方框与字号都由样式表定，颜色随文字；不认识的平台写 IM'
        短名={'lark':'飞书','qq':'QQ'}.get(平台,'IM')
        类名='平台字标'
        if isinstance(附加类,str) and 附加类!='':
            类名=类名+' '+附加类
        return span({'class':类名,'data-dsh-css':样式模块,'aria-hidden':'true'},短名)


class 绑定入口图标(组件):
    '侧栏要的边长。无障碍名字由侧栏自己写'

    def 渲染(自身)->object:
        '十六像素默认，按份额改'
        尺寸=16 if 自身.属性.get('size') is None else 自身.属性['size']
        return svg({
            'width':str(尺寸),'height':str(尺寸),'viewBox':'0 0 24 24',
            'fill':'currentColor','aria-hidden':'true','focusable':'false',
        },path({'d':'M2.01 21L23 12L2.01 3L2 10L17 12L2 14L2.01 21Z'}))
