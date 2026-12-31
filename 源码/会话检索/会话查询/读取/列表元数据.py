'`sessionListMetadata` 投影单元。记录会话是否还没开过轮次，以及最近一次人类提示的时刻'
from __future__ import annotations
lazy from typing import TYPE_CHECKING as 仅类型检查
lazy from dataclasses import dataclass as 数据类
lazy from ....会话.会话投影 import 投影定义
if 仅类型检查:
    from ....内核.会话 import 会话事件

__all__=['列表元数据','列表元数据投影定义']


@数据类(frozen=True)
class 列表元数据:
    '一条会话的列表摘要。检查点字典只在投影注册表边界进出'
    空白:bool
    最近提示时刻:int|None=None

    @classmethod
    def 从状态(类,状态:dict)->列表元数据:
        '从注册表交来的检查点字典收成摘要'
        return 类(状态['blank'],状态['lastPromptAt'])

    def 转字典(自身)->dict:
        '按检查点原键组回字典'
        return {'blank':自身.空白,'lastPromptAt':自身.最近提示时刻}

    def 应用(自身,事件:会话事件)->列表元数据:
        '没有 turn/start 之前都算空白；最近人类提示时刻取 user/message 且来源为 user 的事件时间'
        类型=事件.类型
        还有空白=自身.空白 and 类型!='turn/start'
        上次提示时刻=自身.最近提示时刻
        if 类型=='user/message':
            数据=事件.数据
            来源=数据['source'] if 'source' in 数据 else {}
            if 来源['kind']=='user':#kind 为 user 才是人类提示
                上次提示时刻=事件.时间戳
        if 还有空白==自身.空白 and 上次提示时刻==自身.最近提示时刻:
            return 自身#两项没变就交回同一对象
        return 列表元数据(还有空白,上次提示时刻)


class 列表元数据投影:
    'sessionListMetadata 单元的登记描述：状态在注册表边界是检查点字典'

    @staticmethod
    def 初态(会话头:dict|None=None)->dict:
        '折叠初始状态。会话头不参与初值'
        return 列表元数据(True,None).转字典()

    @staticmethod
    def 应用状态(状态:dict,事件:会话事件)->dict:
        '折进一条事件；状态没变就交回同一份检查点，变更馈送按引用判定'
        当前=列表元数据.从状态(状态)
        下一=当前.应用(事件)
        return 状态 if 下一 is 当前 else 下一.转字典()

    @staticmethod
    def 视图(状态:dict)->dict:
        'wire 视图与折叠状态同值'
        return 状态


列表元数据投影定义=投影定义(
    'sessionListMetadata',1,None,列表元数据投影.初态,列表元数据投影.应用状态,列表元数据投影.视图,
)
