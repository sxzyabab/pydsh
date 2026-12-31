'从已记录的 propose_action 调用恢复提案，从插件记录恢复决定，并定义决定阶段的公共名字'
from __future__ import annotations
lazy from typing import TYPE_CHECKING as 仅类型检查
lazy import json
lazy from ...模型后端.llm import 标识构造工具
lazy from ...内核.会话 import 插件记录工具
lazy from ...工具.值 import 解析数据类,字段,任意json,字段问题,收集错误
lazy from ...基础设施.通用工具 import 是否整值数
lazy from ...会话.会话投影 import 投影定义
if 仅类型检查:
    from ...内核.会话 import 会话事件

__all__=[
    '提议动作','操作卡片投影','会话序号工具',
    '关闭动词','关闭阶段','替换阶段','推导阶段','终态阶段','字段问题',
]

提议动作='propose_action'
关闭动词='dismiss'
关闭阶段='dismissed'
替换阶段='replaced'
推导阶段=(替换阶段,)#由日志派生，不能单独记录
终态阶段=(关闭阶段,)+推导阶段


class 会话序号工具:
    '接纳非负整数为会话日志序号。内核.会话 未导出 SessionSeq'

    @staticmethod
    def 会话序号(值:object)->int:
        '接纳非负整数为会话日志序号。内核.会话 未导出 SessionSeq'
        if not 是否整值数(值) or 值<0:
            raise TypeError('会话序号必须是非负整数，实际为 '+str(值))
        return int(值)


################################ 校验结果 ################################

def _非空串(值:object)->object:
    '长度至少为一的字符串'
    if not isinstance(值,str) or len(值)<1:
        raise ValueError('不能为空')
    return 值


def _去空白正文字(值:object)->object:
    '去掉空白后仍有字符的字符串，交出空白已去掉的文本'
    if not isinstance(值,str):
        raise ValueError('不能为空')
    文本=值.strip()
    if len(文本)==0:
        raise ValueError('不能为空')
    return 文本


def _是json对象(值:object)->object:
    '键都是字符串的对象'
    if not isinstance(值,dict):
        raise ValueError('应为对象')
    for 键 in 值:
        if not isinstance(键,str):
            raise ValueError('键必须是字符串')
    return dict(值)


@解析数据类(错误=ValueError)
class 提案:
    '一张已收下的提案。callId 由提案表给出，载荷里可以没有'
    turn:int=字段(最小值=0)
    action:str=字段(校验=_非空串)
    title:str=字段(校验=_去空白正文字)
    brief:str=字段(校验=_去空白正文字)
    details:dict=字段(校验=_是json对象)


@解析数据类(错误=ValueError)
class 带标识提案(提案):
    '提案表里的一条：callId 必须存在'
    callId:str=字段(校验=_非空串)


@解析数据类(错误=ValueError)
class 决定:
    '一张已记录的决定'
    callId:str=字段(校验=_非空串)
    action:str=字段(校验=_非空串)
    phase:str=字段(校验=_非空串)
    data:任意json|None=字段(默认值=None)


@解析数据类(错误=ValueError)
class 视图:
    '客户端看到的提案表和决定表'
    proposals:dict[带标识提案]=字段()
    decisions:dict[决定]=字段()


@解析数据类(错误=ValueError)
class 状态:
    '检查点状态。view 同时是界面线路值'
    inheritedEventCount:int=字段(最小值=0)
    view:视图
    calls:dict[提案]
    admittedTurn:int|None=字段(默认值=None)
    pendingStatus:dict[float]=字段()
    queued:int=字段(最小值=0)

################################ 投影单元 ################################

class 操作卡片投影:
    '''actionCards 单元：成功的 propose_action 至多每轮收一张，更新的卡片替换尚未开始的旧卡片。

    检查点状态是落盘记录，界面线路值是 类型.操作卡片视图，两者都保持线协议键的 dict。'''
    键='actionCards'
    版本=2

    @classmethod
    def 定义(类)->投影定义:
        '交给会话投影注册表的单元定义。view 同时是界面拿到的线路值'
        return 投影定义(
            类.键,类.版本,类.校验状态,类.初态,类.应用,类.取出视图,类.解析视图,
        )

    @classmethod
    def 初态(类,_会话头:object|None=None,继承事件数:object=0)->dict:
        '空日志的检查点状态'
        return {
            'inheritedEventCount':会话序号工具.会话序号(继承事件数),
            'view':{'proposals':{},'decisions':{}},
            'calls':{},
            'admittedTurn':None,
            'pendingStatus':{},
            'queued':0,
        }

    @classmethod
    def 应用(类,状态:dict,事件:会话事件)->dict:
        '成功的 propose_action 至多每轮收一张；更新的卡片替换尚未开始的旧卡片'
        #序号早于继承水位的事件已经折进初态
        if 事件.序号<状态['inheritedEventCount']:
            return 状态
        类型=事件.类型
        #新回合丢掉还没有结果的调用
        if 类型=='turn/start':
            if len(状态['calls'])==0:
                return 状态
            下一=dict(状态)
            下一['calls']={}
            return 下一
        #拼进下一回合时改排队条数
        if 类型=='agent/inbox/spliced':
            if 事件.数据['target']!='next-turn':
                return 状态
            数据=事件.数据
            移除=数据['removedCount'] if 'removedCount' in 数据 and 数据['removedCount'] is not None else 0
            下一=dict(状态)
            下一['queued']=max(0,状态['queued']-移除+len(数据['inserted']))
            return 下一
        #卡片来源的用户消息清掉已送达的待报
        if 类型=='user/message':
            if 事件.数据['source']['kind']!='action-cards':
                return 状态
            通过=事件.数据['source']['through']
            下一=dict(状态)
            下一['pendingStatus']={键:序号 for 键,序号 in 状态['pendingStatus'].items() if 序号>通过}
            return 下一
        #参数合法的 propose_action 先留在本轮调用表
        if 类型=='tool/call':
            if 事件.数据['name']!=提议动作:
                return 状态
            try:
                原始=json.loads(事件.数据['arguments'])
            except (TypeError,ValueError):#模型写坏的 JSON 不成卡片
                return 状态
            try:
                解析=提案.解析(原始)
            except ValueError:
                return 状态
            调用=dict(状态['calls'])
            收下=解析.转字典()
            收下.pop('callId',None)
            调用[事件.数据['callId']]={'turn':事件.数据['turn'],**收下}
            下一=dict(状态)
            下一['calls']=调用
            return 下一
        #本轮调用有结果时，失败或本轮已收过只删除，否则收进提案
        if 类型=='tool/result':
            调用标识值=事件.数据['message']['toolCallId']
            if 调用标识值 not in 状态['calls']:
                return 状态
            调用=状态['calls'][调用标识值]
            剩余={键:项 for 键,项 in 状态['calls'].items() if 键!=调用标识值}
            消息=事件.数据['message']
            if ('isError' in 消息 and 消息['isError'] is True) or 状态['admittedTurn']==调用['turn']:
                下一=dict(状态)
                下一['calls']=剩余
                return 下一
            决定=dict(状态['view']['decisions'])
            for 较早 in 状态['view']['proposals'].values():
                if 较早['callId'] not in 决定:
                    决定[较早['callId']]={'callId':较早['callId'],'action':较早['action'],'phase':替换阶段}
            提案表=dict(状态['view']['proposals'])
            提案表[调用标识值]={'callId':调用标识值,**调用}
            下一=dict(状态)
            下一['calls']=剩余
            下一['admittedTurn']=调用['turn']
            下一['view']={'proposals':提案表,'decisions':决定}
            return 下一
        #插件决定写入决定表，序号留给下一步通知
        记录=插件记录工具.解析插件记录(事件)
        if 记录 is None or 记录['type']!='plugin:action-cards/decision':
            return 状态
        try:
            收下=决定.解析(记录['data']).转字典()
        except ValueError:
            return 状态
        决定表=dict(状态['view']['decisions'])
        决定表[收下['callId']]=收下
        待报=dict(状态['pendingStatus'])
        待报[收下['callId']]=事件.序号
        下一=dict(状态)
        下一['view']={'proposals':状态['view']['proposals'],'decisions':决定表}
        下一['pendingStatus']=待报
        return 下一

    @classmethod
    def 校验状态(类,值:object)->dict:
        '校验检查点状态。view 同时是界面线路值'
        return 状态.解析(值).转字典()

    @classmethod
    def 解析视图(类,值:object)->dict:
        '视图模式被注册表当成函数调用，失败则抛出'
        return 视图.解析(值).转字典()

    @classmethod
    def 取出视图(类,状态:dict)->dict:
        '界面线路值就是当前状态里的 view'
        return 状态['view']
