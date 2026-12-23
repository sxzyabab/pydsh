'从差异的一侧读浏览器选区，不把对面那一栏带进来'
from __future__ import annotations
__all__=['判断代码侧','读取代码选区']


def 查找代码元素(节点:object)->object|None:
    '往上找到带 data-review-code 的元素'
    当前=节点
    while 当前 is not None:
        数据=getattr(当前,'dataset',None)
        if 数据 is not None and (getattr(数据,'reviewCode',None) is not None or (hasattr(当前,'hasAttribute') and 当前.hasAttribute('data-review-code'))):
            return 当前
        if hasattr(当前,'getAttribute') and 当前.getAttribute('data-review-code') is not None:
            return 当前
        当前=getattr(当前,'parentElement',None)
    return None


def 判断代码侧(根节点:object,节点:object)->str|None:
    '选区从哪一侧开始。单栏的上下文算新侧'
    代码=查找代码元素(节点)
    if 代码 is None or not 根节点.contains(代码):
        return None
    新行=代码.getAttribute('data-new-line')
    if 新行 is None:
        return 'L'
    return 'R'


def 读取代码选区(根节点:object,代码侧:str)->dict|None:
    '只读这一侧的代码片段。跨文件或折叠的选区则 None'
    选区=根节点.ownerDocument.getSelection()
    if 选区 is None or 选区.isCollapsed or 选区.rangeCount==0:
        return None
        if not 根节点.contains(选区.anchorNode) or not 根节点.contains(选区.focusNode):
            return None

        #按这一侧的行号收集相交片段，边沿截到选区
        范围=选区.getRangeAt(0)
    片段=[]
    for 代码 in 根节点.querySelectorAll('[data-review-code]'):
        if 代码侧=='L':
            行号=代码.getAttribute('data-old-line')
        else:
            行号=代码.getAttribute('data-new-line')
        if 行号 is None or not 范围.intersectsNode(代码):
            continue
        部分=根节点.ownerDocument.createRange()
        部分.selectNodeContents(代码)
        if 代码.contains(范围.startContainer):
            部分.setStart(范围.startContainer,范围.startOffset)
        if 代码.contains(范围.endContainer):
            部分.setEnd(范围.endContainer,范围.endOffset)
        文本=部分.toString()
        if 文本!='' or 代码.textContent=='':
            片段.append({'line':int(行号),'text':文本})

    #没有相交行就没有选区，否则从首行拼到末行
    if len(片段)==0:
        return None
    return {
        'side':代码侧,
        'from':片段[0]['line'],
        'to':片段[-1]['line'],
        'text':'\n'.join(片段项['text'] for 片段项 in 片段),
    }
