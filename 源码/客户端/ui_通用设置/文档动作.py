'设置动作里的「打开配置文件」按钮。元数据确认有文档之后才显示'
from __future__ import annotations
from dataclasses import dataclass as 数据类
from typing import TYPE_CHECKING as 仅类型检查
from pywebbridge.元素 import div,span
from ..ui_基础界面组件 import 按钮
from ..ui_基础界面组件 import 组件
from .文档存储 import 文档变了
from .样式_文档动作 import 样式模块,所有样式
if 仅类型检查:
    from .文档存储 import 文档状态

__all__=['文档动作','文档动作规格','读文档动作规格','所有样式']


@数据类(frozen=True)
class 文档动作规格:
    '打开配置文件这一格这一轮要显示的东西'
    状态:str
    打开中:bool
    错误:object|None


def 读文档动作规格(快照:文档状态)->文档动作规格:
    '''文档存储给的快照只在这里读一次。
    status 只有 ready 才显示按钮，
    unavailable 不显示错误，其余状态有错误时显示错误原文。
    error 为 None 时没有错误。
    '''
    错误=None
    if 快照.错误 is not None:
        错误=快照.错误
    return 文档动作规格(
        状态=快照.状态,
        打开中=快照.打开中 is True,
        错误=错误,
    )


class 文档动作(组件):
    '元数据确认有配置文件之后，才显示打开按钮'
    __样式表__=所有样式
    必需份额=('文档存储',)
    __监听事件__=(文档变了,)

    def __init__(自身,属性:dict):
        '换过的控制器只加载一次'
        super().__init__(属性)
        自身.控制器=None

    def 渲染(自身)->object:
        '未就绪时不占位。错误只显示无法打开配置文件'
        控制器=自身.属性['文档存储']
        if 控制器 is not 自身.控制器:
            自身.控制器=控制器
            #加载会同步通知一次快照，所以放在读快照之前
            控制器.加载()
        规格=读文档动作规格(控制器.读快照())
        if 规格.状态!='ready':
            if 规格.状态!='unavailable' and 规格.错误 is not None:
                错误文=str(规格.错误)
                if 错误文!='':
                    return span({
                        'class':'error',
                        'data-dsh-css':样式模块,
                        'role':'alert',
                    },错误文)
            return span({'style':'display:contents'})
        子=[]
        if 规格.错误 is not None:
            子.append(span({
                'class':'error',
                'data-dsh-css':样式模块,
                'role':'alert',
            },'无法打开配置文件'))
        子.append(按钮(
            '打开配置文件',
            变体='outline',
            尺寸='sm',
            禁用=规格.打开中,
            按下=自身.点击_打开按钮,
        ))
        return div({'class':'action','data-dsh-css':样式模块},*子)

    def 点击_打开按钮(自身,_事件:object=None):
        '打开宿主配置文件'
        自身.属性['文档存储'].打开()
