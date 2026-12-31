'输入栏上的计划模式开关。开着时显示，按下执行 /plan off 退出计划模式'
from __future__ import annotations
lazy from dataclasses import dataclass as 数据类
lazy from pywebbridge.元素 import span
lazy from .计划元素 import 计划开关按钮
lazy from ..ui_基础界面组件 import 组件
lazy from .样式_计划模式开关 import 样式模块,所有样式

__all__=['计划模式开关','样式模块','所有样式']

计划投影变了='session/projections-invalidated'#投影集合广播


@数据类(frozen=True)
class 计划模式读数:
    '计划投影的线上值：已记录模式，以及是否有未决选择'
    激活:bool
    未决:bool

    @classmethod
    def 从原始(类,投影:object)->计划模式读数|None:
        '投影缺席就是没有读数。键名是投影协议原文，只在这里读一次'
        if 投影 is None:
            return None
        return 类(bool(投影.get('active')),bool(投影.get('pending')))

    def 目标已开(自身)->bool:
        '待定态按将要切换到的那个状态算'
        if 自身.未决:
            return not 自身.激活
        return 自身.激活


class 计划模式开关(组件):
    '计划模式开着时才出现，按下退出计划模式'
    必需份额=('计划投影','exitPlanMode')
    __样式表__=所有样式
    __监听事件__=(计划投影变了,)#模型侧退出时开关才会消失

    def __init__(自身,属性:dict):
        '记下属性，退出中的状态留到按下时再写'
        super().__init__(属性)
        自身.正在退出=False
        自身.退出失败原因=None

    def 渲染(自身)->object:
        '不在计划模式就交一个不占布局的空壳。退出失败时旁边补一句'
        读数=计划模式读数.从原始(自身.属性['计划投影'].取快照())
        if 读数 is None or not 读数.目标已开():
            return span({'style':'display:contents'})
        不可点=bool(自身.属性.get('locked')) or 自身.正在退出
        子=[计划开关按钮(样式模块,不可点,自身.退出)]
        if 自身.退出失败原因 is not None:
            子.append(span({
                'class':'error',
                'data-dsh-css':样式模块,
                'role':'status',
                'title':str(自身.退出失败原因),
            },'退出计划模式失败'))
        #.wrap 在样式表里定义了横排与间距，按钮与错误提示都放进它
        return span({'class':'wrap','data-dsh-css':样式模块},*子)

    def 退出(自身,_事件:object=None):
        '执行退出。退出过程中与锁定都让按钮点不到'
        自身.正在退出=True
        自身.退出失败原因=None
        try:
            自身.退出失败原因=自身.属性['exitPlanMode']()
        finally:
            #无论成功失败都要放开，否则按钮会永远卡在点不动的状态
            自身.正在退出=False
        自身.刷新()
