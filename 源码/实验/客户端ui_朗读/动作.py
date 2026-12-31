'''回复动作条上的朗读按钮，以及本回合那一段音频元素。

宿主报可用、或这条消息正在读时才出现；正在读的那条始终留着，好让人能停下来。
音频元素放在按钮旁边，由它自己播、自己报到点。
'''
from __future__ import annotations
lazy from pywebbridge.元素 import span
lazy from ...客户端.ui_基础界面组件 import 组件
lazy from .音 import 朗读音
lazy from .状态 import 朗读变了,可读状态
lazy from .控件 import 控件工具
lazy from .样式_朗读 import 所有样式

__all__=['朗读动作']


class 朗读动作(组件):
    '一条助手消息的朗读按钮与它那一段音频'
    __样式表__=所有样式
    必需份额=('会话标识','messageId','阅读器','朗读状态')
    __监听事件__=(朗读变了,)

    def 子组件(自身)->tuple:
        '音频段序号换代就换一个新元素，旧的随标识离场'
        音频=自身.读本消息的音频()
        if 音频 is None:
            return ()
        return (('音频'+str(音频['序号']),朗读音,{'地址':音频['地址'],'到点':音频['到点']}),)

    def 读本消息的音频(自身)->dict|None:
        '这一段音频属于这条消息时交出来，否则没有'
        在读=自身.属性['阅读器'].读在读(自身.属性['会话标识'],自身.属性['messageId'])
        if 在读 is None:
            return None
        return 自身.属性['阅读器'].读音频()

    def 渲染(自身)->object:
        '能读或正在读才画按钮；两者都不成立就只剩不占布局的壳'
        阶段=自身.属性['阅读器'].读在读(自身.属性['会话标识'],自身.属性['messageId'])
        可用=自身.属性['朗读状态'].读()['state']==可读状态
        子=[]
        if 阶段 is not None or 可用:
            子.append(控件工具.描述控件(阶段,'朗读','停止朗读',自身.切换))
        音频=自身.读本消息的音频()
        if 音频 is not None:
            坑=自身.取坑('音频'+str(音频['序号']))
            if 坑 is not None:
                子.append(坑)
        if len(子)==0:
            return span({'style':'display:contents'})
        return span({'style':'display:contents'},*子)

    def 切换(自身,事件:object=None):
        '点了就交给阅读器'
        自身.属性['阅读器'].切换(自身.属性['会话标识'],自身.属性['messageId'])
