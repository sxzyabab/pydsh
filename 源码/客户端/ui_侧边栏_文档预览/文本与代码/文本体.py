from __future__ import annotations
lazy from pywebbridge.元素 import div,pre
lazy from ...ui_基础界面组件 import 组件
lazy from ...ui_侧边栏_右侧 import 页签变了
lazy from .行 import 行们
lazy from ..样式_文本预览 import 样式模块,所有样式

__all__=['文本体','样式模块','所有样式']

def 文本目标(属性:dict)->object|None:
    '导航参数里的目标行。没有则 None'
    信息=属性['页签'].读()
    参数=信息['tab']['navigation']['params'] if 'navigation' in 信息['tab'] else None
    if 参数 is not None and 'line' in 参数:
        return 参数['line']
    return None

def 文本页组(属性:dict)->tuple|None:
    '页偏移与每行原文。不是文本则 None'
    内容=属性.get('content')
    if 内容 is None or 内容.get('kind')!='text':
        return None
    目标=文本目标(属性)
    页=[]
    for 页项 in 内容['pages']:
        页.append((页项.偏移,tuple(行们(页项))))
    return (目标,tuple(页))

class 文本体(组件):
    '没有更具体渲染器时的纯文本。带导航目标行'
    __样式表__=所有样式
    必需份额=('页签',)
    __监听事件__=(页签变了,)#这张签变了就重算

    def 渲染(自身)->object:
        '按源行整批画出各页'
        #不是文本时只留空文档壳
        页组=文本页组(自身.属性)
        if 页组 is None:
            return div({'class':'textDocument','data-dsh-css':样式模块,
                'data-textpreview-plain':''})
        目标,页组=页组

        #每一页按源行号画，命中导航目标的那一行多一个标记
        页节点=[]
        for 偏移,行组 in 页组:
            行描述=[]
            号=偏移
            for 文 in 行组:
                行属性={
                    'class':'line lineTarget' if 号==目标 else 'line',
                    'data-dsh-css':样式模块,
                    'data-textpreview-line':str(号),
                }
                if 号==目标:
                    行属性['data-textpreview-target']=str(号)
                行描述.append(div(行属性,文+'\n'))
                号=号+1
            页节点.append(pre({
                'class':'page',
                'data-dsh-css':样式模块,
                'data-textpreview-page':str(偏移),
            },*行描述))
        return div({
            'class':'textDocument',
            'data-dsh-css':样式模块,
            'data-textpreview-plain':'',
        },*页节点)
