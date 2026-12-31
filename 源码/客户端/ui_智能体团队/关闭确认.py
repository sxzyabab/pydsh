'整页浮层上的关闭确认：请求活过开关所在的那份菜单'
from __future__ import annotations
lazy from pywebbridge.元素 import div,p,span,text
lazy from ..ui_基础界面组件 import 模态规格,模态样式模块,模态样式表
lazy from ..ui_基础界面组件 import 按钮,按钮所有样式
lazy from ..ui_基础界面组件 import 组件
lazy from .异常 import 智能体团队界面错误
lazy from .槽位 import 请求变了
lazy from .样式_关闭确认 import 样式模块,所有样式

__all__=['关闭确认对话框']


class 关闭确认对话框(组件):
    'shell.overlay 的 agent-team.disable 条目。没有请求时不占位置'
    __样式表__=(*模态样式表,*按钮所有样式,*所有样式)
    必需份额=('关闭请求','切换器')
    __监听事件__=(请求变了,)#请求换了才需要重画

    def __init__(自身,属性:dict):
        '保存中与失败句留在实例上。会话标识每轮从请求读'
        super().__init__(属性)
        自身.保存中=False
        自身.失败文=None

    def 读请求(自身)->dict|None:
        '此刻要确认的那一场。没有就是 None'
        请求=自身.属性['关闭请求'].读()
        return 请求 if isinstance(请求,dict) else None

    def 渲染(自身)->object:
        '请求不在时不占位置；其余整棵遮罩与对话框都由这一轮的请求算出'
        if 自身.读请求() is None:
            return span({'style':'display:contents'})
        规格=模态规格.从份额({
            'open':True,
            'title':'确认关闭智能体团队协作？',
            'closeLabel':'关闭',
            'class':'团队确认',
            'onClose':自身.点击_取消,
        })
        return div({'class':'root','data-dsh-css':模态样式模块},
            *规格.拼对话框(自身.点击_取消,自身.画正文(),自身.画页脚()))

    def 画正文(自身)->object:
        '两段说明，失败句接在后面。说明只描述这次关闭做了什么'
        块=[
            p({},text('对话过程中关闭智能体团队协作，将停止共享任务工具和团队协调指令。')),
            p({},text('关闭后可能影响缓存复用、增加后续 token 用量与开销，并影响当前任务的协作效果。')),
        ]
        if 自身.失败文 is not None:
            块.append(p({'class':'error','data-dsh-css':样式模块,'role':'alert'},
                text('无法确认智能体团队协作设置已保存，请重试：'+自身.失败文)))
        return div({'class':'copy','data-dsh-css':样式模块},*块)

    def 画页脚(自身)->list:
        '取消先放，确认关闭在后。保存中两颗都不可按'
        保存中=自身.保存中 is True
        return [
            按钮('取消',变体='outline',附加类='modalAction',
                禁用=保存中,按下=自身.点击_取消),
            按钮('确认关闭',变体='primary',附加类='confirmAction',
                禁用=保存中,按下=自身.点击_确认),
        ]

    def 点击_取消(自身,_事件:object=None):
        '取消把这一场的请求清掉，模式不变'
        请求=自身.读请求()
        if 请求 is None:
            return
        自身.失败文=None
        自身.属性['关闭请求'].清(请求['sessionId'])
        自身.刷新()

    def 点击_确认(自身,_事件:object=None):
        '确认要等保存完才关。失败句留在这里，可以再按一次'
        if 自身.保存中 is True:
            return
        请求=自身.读请求()
        if 请求 is None:
            return
        标识=请求['sessionId']
        自身.保存中=True
        自身.失败文=None
        自身.刷新()
        失败=None
        try:
            自身.属性['切换器'].切换(标识,False)
        except 智能体团队界面错误 as 错误:
            失败=str(错误)
        自身.保存中=False
        if 失败 is None:
            自身.属性['关闭请求'].清(标识)
        else:
            自身.失败文=失败
        自身.刷新()
