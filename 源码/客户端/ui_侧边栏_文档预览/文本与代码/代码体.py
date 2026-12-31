'累积的源文本和高亮。字节内容不画'
from __future__ import annotations
lazy from pywebbridge.元素 import div
lazy from ....工具.工作区路径 import 文件地址工具
lazy from ...ui_基础界面组件 import 代码块
lazy from ...ui_基础界面组件 import 组件
lazy from ...ui_基础界面组件 import 文本度量工具
lazy from ..代码.样式_代码体 import 样式模块,所有样式

__all__=['代码体','样式模块','所有样式']


def 代码份额(属性:dict,文件:dict)->dict:
    '交给代码块的那一份'
    内容=属性['content']
    return {
        'class':'code',
        'code':内容['text'],
        'lang':文本度量工具.路径语言(文件['path']),
        'streaming':not 内容.get('eof'),
        'wrap':属性.get('wrap'),
        'lineNumbers':True,
        'copyLabel':'复制',
        'copiedLabel':'已复制',
        'toolbarLabels':{
            'codeLabel':'代码块',
            'wrapLabel':'自动换行',
            'unwrapLabel':'取消自动换行',
        },
    }


class 代码体(组件):
    '累积的源文本和高亮。字节内容不画'
    __样式表__=所有样式

    def 子组件(自身)->tuple:
        '文本交付时才有代码块'
        内容=自身.属性.get('content')
        if 内容 is None or 内容.get('kind')!='text':
            return ()
        文件=文件地址工具.解析文件地址(自身.属性['resourceAddress'])
        if 文件 is None:
            raise ValueError('ui-sidebar-documentpreview: not a file address "'+str(自身.属性['resourceAddress'])+'"')
        return (('块',代码块,代码份额(自身.属性,文件)),)

    def 渲染(自身)->object:
        '外壳类与换行标记，里面只有代码块的坑'
        内容=自身.属性.get('content')
        换行=自身.属性.get('wrap')
        坑=自身.取坑('块')
        属性={
            'class':'renderer',
            'data-dsh-css':样式模块,
            'data-code-preview':'',
            'data-wrap':'true' if 换行 else 'false',
            'data-content-kind':None if 内容 is None else 内容.get('kind'),
        }
        if 坑 == None:
            return div(属性)
        return div(属性,坑)
