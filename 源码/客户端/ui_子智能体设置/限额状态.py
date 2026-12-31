'subagent 命名空间的限额草稿与投影。模型是共享数据，读写都在本文件的存储类上'
from __future__ import annotations
lazy from dataclasses import dataclass,replace as 替换字段
lazy from collections.abc import Callable as 可调用
lazy from typing import TYPE_CHECKING as 仅类型检查
lazy from ...基础设施.通用工具 import 是否整值数
lazy from ..ui_基础界面组件 import (
    设置表单模型,字段规格,
)
if 仅类型检查:
    from ...依赖.cordis import 上下文
    from ..ui_基础界面组件 import 解析结果

__all__=[
    '限额宿主变了','限额草稿变了',
    '限额字段投影','限额投影','限额草稿态','子智能体限额存储',
]

限额宿主变了='subagent-settings/limits/changed'#限额存储每次写宿主快照后广播
限额草稿变了='subagent-settings/limits-draft/changed'#限额存储每次写草稿态后广播


@dataclass(frozen=True)
class 限额字段投影:
    '一个限额字段的宿主态：存储里有没有显式的覆盖值'
    已覆盖:bool


@dataclass(frozen=True)
class 限额投影:
    '限额节的宿主快照：宿主态、保存态、字段覆盖标记与清稿次数'
    可用:bool
    可写:bool
    保存中:bool
    保存失败:bool
    深度:限额字段投影
    容量:限额字段投影
    清稿次数:int


@dataclass(frozen=True)
class 限额草稿态:
    '限额节的草稿态：有没有改动、有没有解析不出数的字段。只给保存底栏订阅'
    有改动:bool
    有非法:bool


@dataclass
class 子智能体限额存储:
    'subagent 命名空间的限额暂存、投影与解析器。两份快照的唯一所有者'
    上下文:object
    模型:设置表单模型
    解析表:dict#线协议键名到逐键校验器的索引
    动作表:dict#共享设置表单给出的四个动作，键名是它的注入协议
    清稿次数:int
    宿主快照:限额投影|None
    草稿快照:限额草稿态|None

    @classmethod
    def 新建(类,作用域:object,上下文:上下文)->子智能体限额存储:
        '绑定作用域，建两份快照与逐键校验要用的解析器'

        def 造字段(字段名:str,下限:int)->字段规格:
            '在共享数字字段上再卡整数与下限。负零不接受'
            数字=字段规格.数字字段(字段名)
            原解析=数字.解析

            def 转写入(文本:str)->解析结果|None:
                '空草稿清除。非整数、低于下限都不接受'
                写入=原解析(文本)
                if 写入 is None or 写入.清除:
                    return 写入
                取值=写入.取值
                if not 是否整值数(取值) or 取值<下限:
                    return None
                return 写入
            return 替换字段(数字,解析=转写入)

        规格=[造字段('maxDepth',0),造字段('maxActiveSubagents',1)]
        模型=设置表单模型.新建(上下文,作用域,规格)
        存储=类(
            上下文=上下文,
            模型=模型,
            解析表={项.名称:项.解析 for 项 in 规格},
            动作表=模型.动作(),
            清稿次数=0,
            宿主快照=None,
            草稿快照=None,
        )
        存储.写投影()

        def 模型发布():
            '表单每次变化都重算两份快照；相等的快照不写'
            存储.写投影()
        投影退订=模型.上下文.监听('ui-settings-form/changed',模型发布)
        作用域退订=模型.退订

        def 退订全部():
            '模型监听与作用域订阅同一寿命，由 拆除 释放'
            投影退订()
            作用域退订()
        模型.退订=退订全部
        return 存储

    def 读宿主投影(自身)->限额投影|None:
        '当前宿主快照。两次变化之间是同一个对象'
        return 自身.宿主快照

    def 读草稿态(自身)->限额草稿态|None:
        '当前草稿态。两次变化之间是同一个对象'
        return 自身.草稿快照

    def 算宿主投影(自身)->限额投影:
        '宿主快照。覆盖标记取存储里的显式值，不跟草稿走'
        外壳值=自身.模型.外壳()
        return 限额投影(
            可用=外壳值['available'],
            可写=外壳值['writable'],
            保存中=外壳值['saving'],
            保存失败=外壳值['failed'],
            深度=限额字段投影(已覆盖=自身.模型.已存('maxDepth')),
            容量=限额字段投影(已覆盖=自身.模型.已存('maxActiveSubagents')),
            清稿次数=自身.清稿次数,
        )

    def 算草稿态(自身)->限额草稿态:
        '草稿态。只给保存底栏订阅'
        外壳值=自身.模型.外壳()
        return 限额草稿态(有改动=外壳值['dirty'],有非法=外壳值['invalid'])

    def 写投影(自身):
        '两份快照各写一次。与手上那份相等就不写不通知'
        宿主=自身.算宿主投影()
        if 自身.宿主快照!=宿主:
            自身.宿主快照=宿主
            自身.上下文.广播(限额宿主变了)
        草稿=自身.算草稿态()
        if 自身.草稿快照!=草稿:
            自身.草稿快照=草稿
            自身.上下文.广播(限额草稿变了)

    def 取字段文本(自身,字段名:str)->str:
        '这一轮该显示在输入框里的文本。渲染期读一次，不订阅'
        return 自身.模型.字段(字段名)['text']

    def 取字段校验(自身,字段名:str)->可调用:
        '这个字段的逐键校验。空文本合法，解析不出数才算非法'
        解析=自身.解析表[字段名]

        def 校验(文本:str)->bool:
            '这一次输入能不能解析成合法值'
            return 解析(文本) is None
        return 校验

    def 输入字段(自身,字段名:str,文本:str):
        '失焦时把草稿交给暂存。存储只在这里收文本'
        自身.动作表['edit'](字段名,文本)

    def 清字段(自身,字段名:str)->str:
        '清除一个字段的草稿，返回复位后该写回输入框的文本'
        return 自身.动作表['resetField'](字段名)

    def 写设置(自身):
        '把两个字段的暂存一次写入 Host'
        自身.动作表['save']()

    def 清草稿(自身):
        '丢掉两个字段的暂存与保存失败态。清稿次数让输入框在下一次宿主发布时重铺'
        自身.清稿次数=自身.清稿次数+1
        自身.动作表['discard']()

    def 拆除(自身):
        '释放表单监听与作用域订阅'
        自身.模型.拆除()
