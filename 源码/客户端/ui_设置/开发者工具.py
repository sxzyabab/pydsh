'开发者工具偏好。读走设置描述，写走该命名空间的表单'
from __future__ import annotations
lazy from typing import TYPE_CHECKING as 仅类型检查
lazy from .异常 import 界面设置错误
if 仅类型检查:
    from .配置表单 import 配置表单

__all__=['开发者工具偏好']


class 开发者工具偏好:
    '宿主接受之前，依赖这份偏好的功能保持关闭'
    def __init__(自身,表单:配置表单):
        '记下这份命名空间的读取句柄'
        自身.表单=表单

    def 已启用(自身)->bool:
        '已接受值里的 enabled。缺席为关'
        值=自身.表单.已接受值()
        return isinstance(值,dict) and 值.get('enabled') is True

    def setEnabled(自身,启用:bool):
        '写到宿主。被拒时抛出。名字与包外调用方共用，改名前要同轮改调用方'
        if 自身.表单.set('enabled',启用) is not True:
            raise 界面设置错误('开发者工具偏好没有保存成功')
