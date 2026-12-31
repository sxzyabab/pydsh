'通用设置里的代码工作视图开关。偏好对象由份额给，写入走它的方法'
from __future__ import annotations
lazy from dataclasses import dataclass as 数据类
lazy from pywebbridge.元素 import div,span
lazy from ..ui_基础界面组件 import 开关标记
lazy from ..ui_基础界面组件 import 组件
lazy from ..ui_设置 import 设置解析值变了,设置文档变了,设置命名空间变了
lazy from .样式_开发者工具行 import 样式模块,所有样式

__all__=['开发者工具行','所有样式']


@数据类(frozen=True)
class 开发者工具规格:
    '通用设置这一行这一轮要显示的东西'
    启用:bool
    偏好:object


class 开发者工具规格工具:
    '开发者工具行份额的读取'

    @staticmethod
    def 读开发者工具规格(属性:dict)->开发者工具规格:
        '''外部份额只在这里读一次。
        偏好 是 configForms 的服务对象，已启用 是它的方法。'''
        偏好=属性['开发者工具偏好']
        return 开发者工具规格(启用=偏好.已启用(),偏好=偏好)


class 开发者工具行(组件):
    '通用设置里的代码工作视图开关'
    __样式表__=所有样式
    必需份额=('开发者工具偏好',)
    __监听事件__=(设置解析值变了,设置文档变了,设置命名空间变了)

    def __init__(自身,属性:dict):
        '失败提示是本地状态，写入被宿主拒绝后留到下一次成功'
        super().__init__(属性)
        自身.失败=False

    def 渲染(自身)->object:
        '标题、说明、失败提示和开关。开关带的是这一轮的选中态'
        规格=开发者工具规格工具.读开发者工具规格(自身.属性)
        开关=开关标记(
            选中=规格.启用,
            禁用=False,
            标签='显示代码工作视图',
            变更=自身.改,
        )
        左=[
            div({'class':'title','data-dsh-css':样式模块},'显示代码工作视图'),
            div({'class':'description','data-dsh-css':样式模块},
                '开启后，显示轨迹、本轮代码差异，可选择完整的 Agent 预设切换'),
        ]
        if 自身.失败:
            左.append(div({'role':'alert'},'保存失败，请重试'))
        return div({'class':'row','data-dsh-css':样式模块},div({},*左),开关)

    def 改(自身,下一:bool):
        '先清失败再写。宿主拒绝时留下保存失败，然后按已接受值刷新'
        自身.失败=False
        try:
            开发者工具规格工具.读开发者工具规格(自身.属性).偏好.setEnabled(下一)
        except Exception:
            自身.失败=True
        自身.刷新()
