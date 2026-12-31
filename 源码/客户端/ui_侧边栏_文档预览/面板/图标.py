'不换行与换行两枚字形，用于文本预览的换行开关'
from __future__ import annotations
lazy from pywebbridge.元素 import span
lazy from ...ui_基础界面组件 import path,svg
lazy from ...ui_基础界面组件 import 组件

__all__=['不换行字形','换行字形']

_不换行路径='M1.5 2.5H3.5V21.5H1.5V2.5ZM20.5 2.5H22.5V21.5H20.5V2.5ZM14 9L19 12L14 15V13H5V11H14V9Z'
_换行路径='M1.5 2.5H3.5V21.5H1.5V2.5ZM20.5 2.5H22.5V21.5H20.5V2.5ZM6.75 5H11.5A6 6 0 0 1 12 16.98V19L7 16L12 13V14.97A4 4 0 0 0 11.5 7H6.75V5Z'


class 字形(span):
    '二十四视口字形。尺寸与类名都写在外层 span 上'

    def __init__(自身,路径数据:str,尺寸:object,类名:object):
        宽=尺寸 if isinstance(尺寸,int) else 16
        壳={'class':类名} if isinstance(类名,str) and 类名!='' else {}
        super().__init__(壳,svg({
            'width':str(宽),
            'height':str(宽),
            'viewBox':'0 0 24 24',
            'fill':'currentColor',
            'aria-hidden':'true',
        },path({'d':路径数据})))


class 不换行字形(字形):
    '两边距条，直箭头指向右侧：行越过边缘'

    def __init__(自身,尺寸:object=16,类名:object=None):
        super().__init__(_不换行路径,尺寸,类名)


class 换行字形(字形):
    '两边距条，箭头绕回左侧：行折到自身下方'

    def __init__(自身,尺寸:object=16,类名:object=None):
        super().__init__(_换行路径,尺寸,类名)


class 不换行图标16(组件):
    '两边距条，直箭头指向右侧：行越过边缘'

    def 渲染(自身)->object:
        '整枚字形一次画成'
        return span({},不换行字形(
            自身.属性.get('尺寸',16) if isinstance(自身.属性,dict) else 16,
            自身.属性.get('类名') if isinstance(自身.属性,dict) else None))


class 换行图标16(组件):
    '两边距条，箭头绕回左侧：行折到自身下方'

    def 渲染(自身)->object:
        '整枚字形一次画成'
        return span({},换行字形(
            自身.属性.get('尺寸',16) if isinstance(自身.属性,dict) else 16,
            自身.属性.get('类名') if isinstance(自身.属性,dict) else None))
