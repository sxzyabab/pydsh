'主面板阶段：会话根的壳阶段、英雄态与列表摘要里的空白'
from __future__ import annotations
lazy from dataclasses import dataclass as 数据类
lazy from ..约定.快照 import 会话阶段工具

__all__=['主面板规格','主面板规格工具','落定阶段','英雄阶段','活动阶段']

空阶段='blank'
落定阶段='settling'
英雄阶段='hero'
活动阶段='active'


@数据类(frozen=True)
class 主面板规格:
    '阶段为 settling、hero 或 active。缺快照时会话与对话为 None。'
    会话标识:object
    阶段:str
    英雄:bool
    会话:object
    对话:object


class 主面板规格工具:
    '会话列表摘要、子智能体父级与外壳阶段的纯判断'

    @staticmethod
    def 读摘要空白(列表:object,会话标识:object)->object|None:
        '''会话列表里这一行的 blank。
        没有会话标识、列表不是记录或还没有这一行时都是 None，
        调用方据此区分“还没读到”和“确实不空白”。'''
        if 会话标识 is None or type(列表) is not dict:
            return None
        行表=列表.get('byId')
        if type(行表) is not dict or 会话标识 not in 行表:
            return None
        行=行表[会话标识]
        if type(行) is not dict or 'blank' not in 行:
            return None
        return 行['blank']

    @staticmethod
    def 读父级未定(会话:object)->bool:
        '''可继续子智能体的父级还没落定。
        地址不是 continuable，或 parentAvailable 已经给出时都不算未定。'''
        if 会话 is None:
            return False
        子代理=会话.子智能体
        if type(子代理) is not dict:
            return False
        地址=子代理['address'] if 'address' in 子代理 else None
        模式=None
        if type(地址) is dict and 'mode' in 地址:
            模式=地址['mode']
        可用=子代理['parentAvailable'] if 'parentAvailable' in 子代理 else None
        return 模式=='continuable' and 可用 is None

    @staticmethod
    def 读规格(属性:dict)->主面板规格:
        '''份额只在这里读一次。
        会话或对话缺席时外壳按 blank；
        可继续子智能体的父级未定也算落定；
        列表摘要已经证明空白时不算落定，免得整段历史都白等。'''
        会话标识=属性['sessionId'] if 'sessionId' in 属性 else None
        会话源=属性.get('会话')
        会话=None if 会话源 is None else 会话源.读快照()
        对话源=属性.get('对话绑定')
        对话=None if 对话源 is None else 对话源.读快照()
        if 会话 is None or 对话 is None:
            外壳阶段=空阶段
        else:
            外壳阶段=会话阶段工具.会话阶段(会话,对话)
        打开状态=None
        if 会话 is not None:
            打开状态=会话.打开状态
        摘要空白=主面板规格工具.读摘要空白(属性['会话面'].list.取快照(),会话标识)
        #还在 loading 且摘要没证明空白时才落定
        落定=False
        if 会话标识 is not None:
            if 外壳阶段==空阶段 and 打开状态=='loading':
                if 摘要空白 is not True:
                    落定=True
            if 主面板规格工具.读父级未定(会话) is True:
                落定=True
        #没有会话，或空白会话已经打开，内容才走英雄
        英雄=会话标识 is None
        if 会话标识 is not None and 外壳阶段==空阶段:
            英雄=打开状态=='open' or 摘要空白 is True
        if 落定:
            阶段=落定阶段
        elif 英雄 is True:
            阶段=英雄阶段
        else:
            阶段=活动阶段
        return 主面板规格(
            会话标识=会话标识,
            阶段=阶段,
            英雄=英雄,
            会话=会话,
            对话=对话,
        )

