'一段已合成音频的播放元素。地址随描述进页面，播完叫醒等的人'
from __future__ import annotations
lazy from pywebbridge.元素 import audio
lazy from ...客户端.ui_基础界面组件 import 组件

__all__=['朗读音']


class 朗读音(组件):
    '''一段音频。整段一次性交给浏览器，播完回调一次。

    不做跨段无缝拼接：段本来就是句界，接缝处停顿一次是听感上正确的事
    '''
    必需份额=('地址','到点')

    def 渲染(自身)->object:
        '一段音频。自动播放与播放结束回调都挂在元素属性上，不再手动控'
        return audio({
            'src':自身.属性['地址'],
            'autoplay':True,
            '播放结束时':自身.播完,
            'aria-hidden':'true',
        })

    def 播完(自身,事件:object=None):
        '浏览器播完了，把话语权交回业主'
        自身.属性['到点']()
