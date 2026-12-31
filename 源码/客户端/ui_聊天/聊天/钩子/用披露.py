from __future__ import annotations
lazy from ....ui_基础界面组件 import 组件
lazy from ....ui_基础界面组件 import 披露条

__all__=['披露席位工厂','披露席位','聊天披露']


class 披露席位:
    '一份初始折叠的独立披露，无外部订阅'
    def __init__(自身,世代:int=0):
        '记下重置世代'
        自身.世代=世代
        自身.展开世代=None

    def 是否展开(自身)->bool:
        '当前世代是否展开'
        return 自身.展开世代==自身.世代

    def 设展开(自身,打开:bool):
        '显式开合'
        自身.展开世代=自身.世代 if 打开 else None

    def 切换(自身):
        '在开合之间切换'
        自身.展开世代=None if 自身.展开世代==自身.世代 else 自身.世代


class 披露席位工厂:
    '披露席位的铸造'
    @staticmethod
    def 用披露(世代:int=0)->披露席位:
        '铸造披露席位'
        return 披露席位(世代)


class 聊天披露(组件):
    '披露头与正文。开合、箭头、闪烁和正文都按这一轮份额重算'
    __样式表__=()

    def 渲染(自身)->object:
        '整条披露，开合与内容都由这一轮的份额给出'
        属性=自身.属性
        return 披露条(
            标题=属性.get('title') or '',
            打开=属性.get('open') is True,
            可展=属性.get('expandable') is True,
            图标=属性.get('icon'),
            折叠=属性.get('collapsedContent'),
            子=属性.get('children'),
            切换=属性.get('onToggle'),
            附加类=属性.get('class'),
        )
