'计时与身份两个会话投影单元。折叠状态落盘保持字典，视图在线协议边界转字典'
from __future__ import annotations
lazy from typing import TYPE_CHECKING as 仅类型检查
lazy from ..异常 import 子智能体描述符错误
lazy from ..描述符.描述符 import 子智能体描述符工具,可续运行子智能体描述符数据
lazy from ....会话.会话投影 import 投影定义
lazy from ..类型.投影类型 import 计时活动,计时投影 as 计时投影视图,身份投影 as 身份投影视图
if 仅类型检查:
    from ....内核.会话 import 会话事件

class 计时投影:
    '围绕子体自身耐久描述符折叠回合边界。状态是投影折叠状态，保持字典'
    @staticmethod
    def 初始()->dict:
        '计时折叠初始状态'
        return {'descriptorSeen':False,'settledMs':0}

    @staticmethod
    def 应用(状态:dict,事件:会话事件)->dict:
        '状态为 dict，事件为会话事件对象'
        类型=事件.类型
        时刻=事件.时间戳
        #描述符前的回合起点先挂起，描述符到达后再接上
        if 类型=='turn/start':
            if 'descriptorSeen' in 状态 and 状态['descriptorSeen']:
                下一=dict(状态)
                下一['active']={'since':时刻,'through':时刻}
                return 下一
            下一=dict(状态)
            下一['pendingTurnStart']=时刻
            return 下一
        if 类型=='subagent/descriptor':
            活动起点=None
            if 'active' in 状态 and 状态['active'] is not None:
                活动=状态['active']
                活动起点=活动['since'] if 'since' in 活动 else None
            elif 'pendingTurnStart' in 状态:
                活动起点=状态['pendingTurnStart']
            下一={'descriptorSeen':True,'settledMs':0}
            if 活动起点 is not None:
                下一['active']={'since':活动起点,'through':时刻}
            return 下一
        #描述符之后的 turn/end 才把时长折进 settledMs
        if 类型=='turn/end':
            if 'descriptorSeen' not in 状态 or not 状态['descriptorSeen']:
                if 'pendingTurnStart' not in 状态:
                    return 状态
                下一=dict(状态)
                下一.pop('pendingTurnStart',None)
                return 下一
            if 'active' not in 状态 or 状态['active'] is None:
                return 状态
            活动=状态['active']
            下一={字段名:字段值 for 字段名,字段值 in 状态.items() if 字段名!='active'}
            结算毫秒=状态['settledMs'] if 'settledMs' in 状态 else 0
            下一['settledMs']=结算毫秒+max(0,时刻-活动['since'])
            return 下一
        #其它事件只推动开放区间的截止
        if 'active' not in 状态 or 状态['active'] is None:
            return 状态
        下一=dict(状态)
        下一['active']=dict(状态['active'])
        下一['active']['through']=时刻
        return 下一

    @staticmethod
    def 视图(状态:dict)->计时投影视图:
        '计时投影公开视图。没有开放区间时活动为 None'
        结算毫秒=状态['settledMs'] if 'settledMs' in 状态 else 0
        活动=None
        if 'active' in 状态 and 状态['active'] is not None:
            活动=计时活动(状态['active']['since'],状态['active']['through'])
        return 计时投影视图(结算毫秒,活动)

def 计时线视图(状态:dict)->dict:
    '把计时折叠状态收成客户端可见字典'
    return 计时投影.视图(状态).转字典()

子智能体计时投影定义=投影定义(
    'subagentTiming',2,None,计时投影.初始,计时投影.应用,计时线视图,
)

class 身份投影:
    '从 subagent/descriptor 事件后写折叠耐久模式与标签身份。状态是投影折叠状态，保持字典'
    @staticmethod
    def 描述符身份(事件:会话事件)->身份投影视图|None:
        '解释一条 subagent/descriptor 事件的身份；载荷不可信时无值'
        try:
            描述符=子智能体描述符工具.还原([事件])
        except 子智能体描述符错误:
            描述符=None
        if 描述符 is None:
            return None
        序号=事件.序号
        if not isinstance(描述符,可续运行子智能体描述符数据):
            return 身份投影视图('one-shot',序号,描述符.标签)
        return 身份投影视图('continuable',序号,描述符.标签)

    @staticmethod
    def 初始()->dict:
        '身份折叠初始状态'
        return {}

    @staticmethod
    def 应用(状态:dict,事件:会话事件)->dict:
        '状态为 dict，事件为会话事件对象'
        if 事件.类型!='subagent/descriptor':
            return 状态
        身份=身份投影.描述符身份(事件)
        if 身份 is None:
            return {}
        return {'identity':身份.转字典()}#检查点要能结构化克隆，折叠状态只留字典

    @staticmethod
    def 视图(状态:dict)->身份投影视图|None:
        '无身份则 None。状态为 dict'
        if 'identity' in 状态:
            return 身份投影视图.从原始(状态['identity'])
        return None

def 身份线视图(状态:dict)->dict|None:
    '把身份折叠状态收成客户端可见字典。没有合法描述符时为 None'
    身份=身份投影.视图(状态)
    if 身份 is None:
        return None
    return 身份.转字典()

子智能体身份投影定义=投影定义(
    'subagent',2,None,身份投影.初始,身份投影.应用,身份线视图,
)
