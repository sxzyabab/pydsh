'''编程式工具调用运行时：登记一份 ptcRuntime 实现。程序、预算与基底失败落在运行结果，仅约定误用才拒绝。'''
from __future__ import annotations
lazy import re
lazy from typing import TYPE_CHECKING as 仅类型检查
lazy from ...依赖.cordis import 服务
lazy from . import 异常,类型
lazy from .异常 import 编程式工具调用运行时错误
lazy from .类型 import (
    绑定错误类,绑定命名空间,运行请求,运行规格,
    运行沙箱,运行失败,运行结果,运行失败种类,
)
if 仅类型检查:
    from ...依赖.cordis import 上下文

__all__=[
    '保留绑定全局','保留错误成员','双下划线成员','可移植保留字',
    '编程式工具调用运行时','编程式工具调用运行时错误',
    '绑定错误类','绑定命名空间','运行请求','运行规格',
    '运行沙箱','运行失败','运行结果','运行失败种类',
]

保留绑定全局=frozenset([
    'console','inspect','Image',#运行时输出全局
    '__dsh_main__','__builtins__','__name__','__debug__',#Python 引导槽
])

保留错误成员=frozenset([
    'name','message','stack',#JS Error
    'args','with_traceback','add_note',#Python 异常协议
])

双下划线成员=re.compile(r'^__.+__\Z')#__x__ 形态

可移植保留字=frozenset([#ECMAScript ∪ Python 保留字
    'await','break','case','catch','class','const','continue','debugger','default','delete','do',
    'else','enum','export','extends','false','finally','for','function','if','import','in',
    'instanceof','new','null','return','super','switch','this','throw','true','try','typeof',
    'var','void','while','with','yield','let','static','implements','interface','package',
    'private','protected','public','arguments','eval',
    'False','None','True','and','as','assert','async','def','del','elif','except','from',
    'global','is','lambda','nonlocal','not','or','pass','raise','match','type','_',
])

class 编程式工具调用运行时(服务):
    '登记一个 ptcRuntime 实现。程序、预算与基底失败落在运行结果；仅约定误用才拒绝'
    def __init__(自身,上下文:上下文):
        '登记为 ptcRuntime'
        super().__init__(上下文,'ptcRuntime')

    def 语言(自身)->str:
        'run 期望的小写语言标识'
        raise 编程式工具调用运行时错误('编程式工具调用运行时.语言 须由实现类提供')

    def 隔离(自身)->str:
        '小写执行基底标识'
        raise 编程式工具调用运行时错误('编程式工具调用运行时.隔离 须由实现类提供')

    def 执行说明(自身)->str:
        '提供方拥有的用法说明'
        return ''

    def 沙箱模式(自身)->str|None:
        '文件政策模式；无围栏则为空'
        return None

    def 超时(自身):
        '超时上下限；不支持覆盖则为空'
        return None

    def 解析执行(自身,请求:运行请求)->运行规格:
        '验证支持的选项并填入目录与截止。请求是运行请求'
        raise 编程式工具调用运行时错误('编程式工具调用运行时.解析执行 须由实现类提供')

    def 运行程序(自身,规格:运行规格)->运行结果:
        '执行完整输入；程序结局为运行结果。规格是运行规格'
        raise 编程式工具调用运行时错误('编程式工具调用运行时.运行程序 须由实现类提供')

default=编程式工具调用运行时
