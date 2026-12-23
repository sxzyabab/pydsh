'按组合声明模型看见工具的方式。native 发全部工具，其余只发 run_code'
from __future__ import annotations
from typing import TYPE_CHECKING as 仅类型检查
from ...工具.值 import 解析数据类,字段
from ...依赖.schemastery import 枚举字段
if 仅类型检查:
    from ...依赖.cordis import 上下文

配置模式={
    'mode':枚举字段('native','ptc',可空=False),
}

@解析数据类(错误=ValueError)
class 呈现选择:
    '一次组合声明的工具呈现方式。模式值就是工具服务认的线协议值'
    模式:str=字段(键名='mode')

    @classmethod
    def 从原始(类,配置值:dict)->呈现选择:
        '本包唯一的边界转换：加载器校验过的配置字典收成值对象'
        return 类(配置值['mode'])

    def 是否原生(自身)->bool:
        '原生呈现当场声明，不依赖程序运行时'
        return 自身.模式=='native'

class 智能体工具发现插件:
    'native 当场声明。ptc 要等运行时出现，否则这条预设会被报成不可用'
    依赖=['tools']
    Config=配置模式

    def __init__(自身,上下文:上下文,配置值:dict):
        '记下上下文，并把原始配置收成呈现选择'
        自身.上下文=上下文
        自身.选择=呈现选择.从原始(配置值)

    def 初始化(自身):
        'native 当场呈现，ptc 等到 ptcRuntime 再呈现'
        if 自身.选择.是否原生():
            自身.上下文.tools.呈现为(自身.选择.模式)
            return
        自身.上下文.依赖启动(['ptcRuntime'],自身.运行时就绪)

    def 运行时就绪(自身,运行时上下文:上下文,*位置参数:object):
        '运行时到位后才声明；位置参数接加载器多传的那份配置'
        运行时上下文.tools.呈现为(自身.选择.模式)

__all__=('配置模式','智能体工具发现插件')

default=智能体工具发现插件
