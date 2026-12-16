'输入栏上的计划模式开关。开着时显示，按下执行 /plan off 退出计划模式'
from pywebbridge.元素 import span
from .计划元素 import 计划开关按钮
from ..ui_基础界面组件 import 组件
from .样式_计划模式开关 import 样式模块,所有样式

__all__=['计划模式开关','样式模块','所有样式']

计划投影变了='session/projections-invalidated'#投影集合广播


def 目标处于计划模式(投影):
    '投影缺席就当没开。待定态按将要切换到的那个状态算'
    if 投影 is None:
        return False
    当前已开=bool(投影.get('active'))
    if 投影.get('pending'):
        return not 当前已开
    return 当前已开


class 计划模式开关(组件):
    '计划模式开着时才出现，按下退出计划模式'
    必需份额=('计划投影','exitPlanMode')
    __样式表__=所有样式
    __监听事件__=(计划投影变了,)#模型侧退出时开关才会消失

    def __init__(自身,属性):
        '记下属性，退出中的状态留到按下时再写'
        super().__init__(属性)
        自身.正在退出=False
        自身.退出失败原因=None

    def 渲染(自身):
        '不在计划模式就交一个不占布局的空壳。退出失败时旁边补一句'
        if not 目标处于计划模式(自身.属性['计划投影'].取快照()):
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

    def 退出(自身,_事件=None):
        '执行退出。退出过程中与锁定都让按钮点不到'
        自身.正在退出=True
        自身.退出失败原因=None
        try:
            自身.退出失败原因=自身.属性['exitPlanMode']()
        finally:
            #无论成功失败都要放开，否则按钮会永远卡在点不动的状态
            自身.正在退出=False
        自身.刷新()
