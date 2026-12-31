'提问行。能回到回答面板时在行尾给入口，其余退回普通工具行'
from __future__ import annotations
lazy from collections.abc import Callable as 可调用
lazy from dataclasses import dataclass as 数据类,replace as 替换
lazy from typing import TYPE_CHECKING as 仅类型检查
lazy from pywebbridge.元素 import button
lazy from ...ui_基础界面组件 import icons
lazy from ..模型.提问 import 提问解析
lazy from ..模型.工具行材料 import 行状态
lazy from ..模型.工具块 import 工具块读取
lazy from .工具行 import 工具行,聊天变了
lazy from .样式_问题工具表行 import 样式模块 as 面板样式
if 仅类型检查:
    from ..模型.工具行材料 import 工具行材料

__all__=['提问行','提问呈现']

投影变了='session/projections-invalidated'#会话投影作废时广播
回答文字='回答'
查看回答文字='查看回答'
已取消摘要='已取消'
已中断摘要='已中断'
等待回答摘要='等待回答'
已继续摘要='已继续工作，仍可回答'
已结束摘要='已结束'
取消说明='本轮已取消，未提交回答'
中断说明='本轮已中断，未提交回答'
等待说明='等待中的问题仍可在输入框中回答'
结束说明='该问题已结束，结果见下方对话'
取消码='ASK_CANCELLED'
中断码='ASK_ABORTED'
未知结果码='TOOL_OUTCOME_UNKNOWN'
投影可答键='active'
投影已结算键='settled'
收件箱键=('next-step','next-turn')
回复来源种类='user-question-reply'


@数据类(frozen=True)
class 提问呈现:
    '''提问行这一轮该显示什么。

    摘要为空时行上不挂后缀；转录是展开后的问答卡，
    缺席表示这一轮退回普通工具行；面板是行尾入口，缺席就没有按钮。'''
    摘要:str
    状态:行状态
    转录:dict|None
    面板:object|None
    面板文字:str


class 提问行(工具行):
    '待答、已答、取消或中断的提问。行尾可以回到回答面板'
    必需份额=('block','toolName','callId','提问面','收件面')
    __监听事件__=(聊天变了,投影变了)#能不能重开面板由投影决定，调用块由对话快照换

    def __init__(自身,属性:dict|None=None,**关键字参数:object):
        '呈现先置空，首轮材料里算出来'
        自身.呈现=提问呈现(
            摘要='',状态=行状态.成功,转录=None,面板=None,面板文字=回答文字)
        合并=dict(属性 if 属性 is not None else {})
        合并.update(关键字参数)
        super().__init__(合并)

    def 取提问卡(自身)->dict|None:
        '这一轮的提问转录。展开体取它'
        return 自身.呈现.转录

    ################################ 投影与收件箱 ################################

    @staticmethod
    def 取投影行(快照:object,键:str,调用标识:object)->dict|None:
        '投影快照里这一次调用的行。快照不是记录时没有'
        if type(快照) is not dict:
            return None
        for 行 in 快照.get(键) or ():
            if type(行) is dict and 行.get('callId')==调用标识:
                return 行
        return None

    @staticmethod
    def 匹配回复(消息:object,调用标识:object)->bool:
        '这条收件箱消息是不是本次提问的回复'
        if not 工具块读取.是记录(消息) or not 工具块读取.是记录(消息.get('source')):
            return False
        来源=消息['source']
        return 来源.get('kind')==回复来源种类 and 来源.get('callId')==调用标识

    @classmethod
    def 取排队回复(类,快照:object,调用标识:object)->dict|None:
        '收件箱里还没被接纳的回答'
        if type(快照) is not dict:
            return None
        for 键 in 收件箱键:
            for 消息 in 快照.get(键) or ():
                if 类.匹配回复(消息,调用标识):
                    return 消息
        return None

    @staticmethod
    def 是答案为空(记录:object)->bool:
        '答案列表为空或没有这一项'
        if type(记录) is not dict or 'answers' not in 记录:
            return True
        return len(记录['answers'])==0

    @staticmethod
    def 取答案(记录:object)->list|None:
        '投影行里的答案列表。没有这一项时为 None'
        if type(记录) is not dict or 'answers' not in 记录:
            return None
        return 记录['answers']

    @staticmethod
    def 造未答卡(问题:tuple|None,说明:str)->dict|None:
        '还没答的那张卡。问题读不出时没有卡'
        if 问题 is None:
            return None
        return {'kind':'unanswered','questions':问题,'verdict':说明}

    ################################ 材料 ################################

    def 细化材料(自身,材料:工具行材料,块:dict)->工具行材料:
        '''按投影与收件箱定出这一行说什么、能不能回到面板。

        投影列出所有还能作答的定时提问，所以能不能重开面板由它决定，
        而不是看结果里那句 pending —— 那句在用户答完之后仍然留着。'''
        属性=自身.属性
        调用标识=属性['callId']
        视图=属性['提问面'].取快照()
        可答=自身.取投影行(视图,投影可答键,调用标识) is not None
        已结算=自身.取投影行(视图,投影已结算键,调用标识)
        排队=自身.取排队回复(属性['收件面'].取快照(),调用标识)
        参数原文=材料.输入原文 or ''
        问题=提问解析.读问题条目(参数原文)
        自身.呈现=自身.算呈现(块,材料,问题,可答,已结算,排队,调用标识)
        if 自身.呈现.转录 is not None:
            材料=替换(材料,输入原文=None,输出=None)
        return 替换(材料,摘要=自身.呈现.摘要,状态=自身.呈现.状态)

    ################################ 呈现 ################################

    def 算呈现(自身,块:dict,材料:工具行材料,问题:tuple|None,可答:bool,已结算:dict|None,排队:dict|None,调用标识:object)->提问呈现:
        '这一次提问落在哪一种：取消、中断、等待、已继续、已结束或已答'
        错误=块.get('error')
        码=错误.get('code') if type(错误) is dict else None
        if 码==取消码:
            return 提问呈现(摘要=已取消摘要,状态=行状态.成功,
                转录=自身.造未答卡(问题,取消说明),面板=None,面板文字=回答文字)
        if 码==中断码:
            return 提问呈现(摘要=已中断摘要,状态=行状态.已停止,
                转录=自身.造未答卡(问题,中断说明),面板=None,面板文字=回答文字)
        if 材料.状态 is 行状态.运行中:
            面板=自身.重开动作(调用标识) if 可答 else None
            return 提问呈现(摘要=等待回答摘要,状态=材料.状态,
                转录=None,面板=面板,面板文字=回答文字)
        if 码==未知结果码 and (可答 or 已结算 is not None):
            return 自身.算未知结果(问题,可答,已结算,调用标识)
        if 'kind' in 块 and 材料.状态 is 行状态.成功:
            return 自身.算成功(块,材料,问题,可答,已结算,调用标识)
        if 可答 and 排队 is not None:
            return 自身.算排队(参数原文=材料.输入原文 or '',问题=问题,
                排队=排队,调用标识=调用标识)
        return 提问呈现(摘要=材料.摘要,状态=材料.状态,
            转录=None,面板=None,面板文字=回答文字)

    def 算未知结果(自身,问题:tuple|None,可答:bool,已结算:dict|None,调用标识:object)->提问呈现:
        '崩溃修复留下的未知结果：还能答、已结束或已答'
        if 可答:
            return 提问呈现(摘要=已继续摘要,状态=行状态.成功,
                转录=自身.造未答卡(问题,等待说明),
                面板=自身.重开动作(调用标识),面板文字=回答文字)
        if 自身.是答案为空(已结算):
            return 提问呈现(摘要=已结束摘要,状态=行状态.成功,
                转录=自身.造未答卡(问题,结束说明),面板=None,面板文字=回答文字)
        呈现=提问解析.计算已答呈现(问题,自身.取答案(已结算))
        面板=None
        面板文字=回答文字
        if 呈现.记录 is not None:
            面板=自身.复查动作(调用标识,呈现.记录)
            面板文字=查看回答文字
        return 提问呈现(摘要=呈现.摘要,状态=行状态.成功,
            转录=呈现.转录,面板=面板,面板文字=面板文字)

    def 算成功(自身,块:dict,材料:工具行材料,问题:tuple|None,可答:bool,已结算:dict|None,调用标识:object)->提问呈现:
        '已结算的成功结果：待答、已结束或已答三种'
        #没有文本就只留材料上的摘要
        文本=工具块读取.计算单结果文本(块)
        if 文本 is None:
            return 提问呈现(摘要=材料.摘要,状态=材料.状态,
                转录=None,面板=None,面板文字=回答文字)
        if 提问解析.是待答结果(文本):
            if 可答:
                return 提问呈现(摘要=已继续摘要,状态=材料.状态,
                    转录=自身.造未答卡(问题,等待说明),
                    面板=自身.重开动作(调用标识),面板文字=回答文字)
            if 自身.是答案为空(已结算):
                return 提问呈现(摘要=已结束摘要,状态=材料.状态,
                    转录=自身.造未答卡(问题,结束说明),面板=None,面板文字=回答文字)
        #待答走重开或已结束，其余按已答呈现
        答案=提问解析.读答案条目(文本) if 已结算 is None else 自身.取答案(已结算)
        呈现=None if 答案 is None else 提问解析.计算已答呈现(问题,答案)
        摘要=材料.摘要
        if 呈现 is not None:
            摘要=呈现.摘要
        else:
            备选=提问解析.计算已答摘要(文本)
            if 备选 is not None:
                摘要=备选
        面板=None
        面板文字=回答文字
        if 已结算 is not None and 呈现 is not None and 呈现.记录 is not None:
            面板=自身.复查动作(调用标识,呈现.记录)
            面板文字=查看回答文字
        return 提问呈现(
            摘要=摘要,
            状态=材料.状态,
            转录=None if 呈现 is None else 呈现.转录,
            面板=面板,
            面板文字=面板文字,
        )

    def 算排队(自身,参数原文:str,问题:tuple|None,排队:dict,调用标识:object)->提问呈现:
        '排队回复只在这一行查看，面板不再可编辑'
        答案=提问解析.读排队答案(排队,调用标识)
        if 答案 is None:
            return 提问呈现(摘要=已继续摘要,状态=行状态.成功,
                转录=None,面板=自身.重开动作(调用标识),面板文字=回答文字)
        呈现=提问解析.计算已答呈现(提问解析.读问题条目(参数原文),答案)
        if 呈现.记录 is None:
            return 提问呈现(摘要=已继续摘要,状态=行状态.运行中,
                转录=None,面板=自身.重开动作(调用标识),面板文字=回答文字)

        def 不打开()->bool:
            '面板不在，行摘要已给出答案'
            return False
        return 提问呈现(摘要=呈现.摘要,状态=行状态.运行中,
            转录=呈现.转录,面板=不打开,面板文字=查看回答文字)

    ################################ 面板动作 ################################

    def 重开动作(自身,调用标识:object)->可调用|None:
        '把回答面板放回输入框。没有面板就是假'
        揭示=自身.属性.get('revealPanel')
        if 揭示 is None:
            return None

        def 重开()->object:
            '调用方拿布尔值判断面板开没开'
            return 揭示(调用标识)
        return 重开

    def 复查动作(自身,调用标识:object,记录:dict)->可调用|None:
        '打开只读回答面板'
        复核=自身.属性.get('reviewPanel')
        if 复核 is None:
            return None

        def 查看回答()->object:
            '没有面板就当没打开'
            return 复核(调用标识,记录)
        return 查看回答

    ################################ 行尾 ################################

    def 计算行尾(自身,材料:工具行材料)->tuple:
        '回答面板入口。先试打开面板，没打开再展开这一行'
        动作=自身.呈现.面板
        if 动作 is None:
            return ()
        return (button({
            'data-dsh-css':面板样式,
            'class':'panelButton',
            'type':'button',
            '被点击时':自身.点击_面板按钮,
            '键按下时':自身.键停,
        },icons.具名图标.提问14({}),自身.呈现.面板文字),)

    def 点击_面板按钮(自身,事件:object):
        '面板打开了就不展开这一行'
        事件.stopPropagation()
        动作=自身.呈现.面板
        if 动作 is None:
            return
        if 动作() is not True:
            自身.点击_行()
