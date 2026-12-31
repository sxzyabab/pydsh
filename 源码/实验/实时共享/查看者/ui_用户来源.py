'用户气泡上方的分享来源。只选 source 带合法 share-viewer 的用户行'
from __future__ import annotations
lazy from pywebbridge.元素 import span,text
lazy from ....客户端.ui_基础界面组件 import 组件
lazy from ..样式_用户来源 import 样式模块,所有样式

__all__=['分享查看者作者','共享会话来源']


def 分享查看者作者(来源:object)->str|None:
    '不是 share-viewer 就没有作者'
    if not isinstance(来源,dict):
        return None
    主体=来源.get('principal')
    if not isinstance(主体,dict) or 主体.get('kind')!='share-viewer':
        return None
    行动者=主体.get('actor')
    if not isinstance(行动者,dict) or not isinstance(行动者.get('subjectId'),str) or 行动者['subjectId']=='':
        return None
    return 行动者['subjectId']


def 来源文(属性:dict)->str:
    '用词典里的 inputOrigin.sharedSession'
    主体=属性.get('subjectId') or 属性.get('value') or ''
    译函数=属性.get('t')
    if callable(译函数):
        return 译函数('inputOrigin.sharedSession').replace('{subjectId}',主体)
    return '来自会话分享【'+主体+'】'


class 共享会话来源(组件):
    '主体过长就省略，不撑宽气泡'
    __样式表__=所有样式

    def 渲染(自身)->object:
        '按当前份额写来源文字'
        return span({'class':'origin','data-dsh-css':样式模块},text(来源文(自身.属性)))
