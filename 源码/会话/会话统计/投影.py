'`sessionStats` 投影单元。打开步骤是尚未结束的一步，待处理调用是已派发、尚未收到结果的工具调用。检查点字典只在注册表边界进出'
from __future__ import annotations
lazy from dataclasses import dataclass as 数据类, replace as 替换
lazy from typing import TYPE_CHECKING as 仅类型检查
lazy from ...基础设施.通用工具 import 是否有限数
lazy from ...模型后端.llm import 助手流工具#嵌入流首 token
lazy from ..会话投影 import 投影定义
if 仅类型检查:
    from ...内核.会话 import 会话事件

__all__=['会话统计投影定义']#仅中文公开名


################################ 值类型 ################################
@数据类(frozen=True)
class 步骤边界:
    '尚未结束的一步：回合、步骤与两个计时边界'
    回合:int
    步骤:int
    起始毫秒:int
    首令牌毫秒:int|None=None


@数据类(frozen=True)
class 调用派发:
    '一次工具调用的派发时刻。结果回来时按调用标识与它配对'
    调用标识:str
    派发毫秒:int


@数据类(frozen=True)
class 在途调用:
    '已派发、尚未收到结果的工具调用。同一调用标识只留一条，再派发时换成新时刻'
    派发:tuple=()

    @classmethod
    def 从原始(类,记录:dict)->在途调用:
        '从检查点的 pendingCalls 字典收成按记录顺序排列的派发'
        return 类(tuple(调用派发(调用标识,记录[调用标识]) for 调用标识 in 记录))

    def 转字典(自身)->dict:
        '按调用标识组回检查点的 pendingCalls 字典'
        return {项.调用标识:项.派发毫秒 for 项 in 自身.派发}

    def 记录(自身,调用标识:str,时刻:int)->在途调用:
        '记下一次派发。同一标识再派发时原地换时刻，检查点里的键序因此不漂'
        已有=False
        下一=[]
        for 项 in 自身.派发:
            if 项.调用标识==调用标识:
                已有=True
                下一.append(调用派发(调用标识,时刻))
            else:
                下一.append(项)
        if not 已有:
            下一.append(调用派发(调用标识,时刻))
        return 在途调用(tuple(下一))

    def 获取派发时刻(自身,调用标识:str|None)->int|None:
        '该标识的派发时刻；没有这次调用时为空'
        for 项 in 自身.派发:
            if 项.调用标识==调用标识:
                return 项.派发毫秒
        return None

    def 移除(自身,调用标识:str|None)->在途调用:
        '摘掉该标识。调用方先取到派发时刻，因此这里一定有这一条'
        return 在途调用(tuple(项 for 项 in 自身.派发 if 项.调用标识!=调用标识))

    def 是否为空(自身)->bool:
        '没有还在等结果的调用'
        return len(自身.派发)==0


@数据类(frozen=True)
class 会话统计状态:
    '整份日志的累计值加两个在途边界。注册表边界上以检查点字典进出'
    轮次:int=0
    步数:int=0
    模型毫秒:int=0
    工具毫秒:int=0
    首令牌毫秒:int=0
    首令牌步数:int=0
    解码毫秒:int=0
    解码令牌:int=0
    末轮次:int|None=None
    打开步骤:步骤边界|None=None
    待处理调用:在途调用=在途调用()

    @classmethod
    def 从原始(类,记录:dict)->会话统计状态:
        '从注册表交来的检查点字典收成折叠状态'
        步骤记录=记录['openStep']
        步骤=None if 步骤记录 is None else 步骤边界(
            步骤记录['turn'],步骤记录['step'],步骤记录['startTime'],步骤记录['firstTokenTime'])
        return 类(
            记录['turns'],记录['steps'],记录['llmMs'],记录['toolMs'],
            记录['ttftMs'],记录['ttftSteps'],记录['decodeMs'],记录['decodeTokens'],
            记录['lastTurn'],步骤,在途调用.从原始(记录['pendingCalls']),
        )

    def 转字典(自身)->dict:
        '按检查点的驼峰键重新生成完整字典'
        步骤=None
        if 自身.打开步骤 is not None:
            步骤={
                'turn':自身.打开步骤.回合,
                'step':自身.打开步骤.步骤,
                'startTime':自身.打开步骤.起始毫秒,
                'firstTokenTime':自身.打开步骤.首令牌毫秒,
            }
        return {
            'turns':自身.轮次,'steps':自身.步数,
            'llmMs':自身.模型毫秒,'toolMs':自身.工具毫秒,
            'ttftMs':自身.首令牌毫秒,'ttftSteps':自身.首令牌步数,
            'decodeMs':自身.解码毫秒,'decodeTokens':自身.解码令牌,
            'lastTurn':自身.末轮次,
            'openStep':步骤,
            'pendingCalls':自身.待处理调用.转字典(),
        }

    def 成视图(自身)->dict:
        '按客户端读的 totals 子集重新生成字典'
        return {
            'turns':自身.轮次,'steps':自身.步数,
            'llmMs':自身.模型毫秒,'toolMs':自身.工具毫秒,
            'ttftMs':自身.首令牌毫秒,'ttftSteps':自身.首令牌步数,
            'decodeMs':自身.解码毫秒,'decodeTokens':自身.解码令牌,
        }

    def 折进(自身,事件:会话事件)->会话统计状态:
        '折进一条会话事件；与本状态无关的事件原样交回自身'
        类型=事件.类型
        数据=事件.数据
        时刻=事件.时间戳

        #步骤开始时打开这一步，记下起始时刻
        if 类型=='step/start':
            return 替换(自身,打开步骤=步骤边界(数据['turn'],数据['step'],时刻))

        #一次尝试带来首个输出令牌时补上它；已经记过或这次没带来就保持原状态
        if 类型=='assistant/attempt':
            开放=自身.打开步骤
            if 开放 is None or 开放.回合!=数据['turn'] or 开放.步骤!=数据['step']:
                return 自身
            尝试首令牌=助手流工具.助手流首令牌时间(数据['stream'] if 'stream' in 数据 else [])
            if 开放.首令牌毫秒 is not None or 尝试首令牌 is None:
                return 自身
            return 替换(自身,打开步骤=替换(开放,首令牌毫秒=尝试首令牌))

        #助手消息到来时结算模型耗时，并累计首令牌与解码
        if 类型=='assistant/message':
            开放=自身.打开步骤
            if 开放 is None or 开放.回合!=数据['turn'] or 开放.步骤!=数据['step']:
                return 自身
            流首=助手流工具.助手流首令牌时间(数据['stream'] if 'stream' in 数据 else [])
            首令牌=开放.首令牌毫秒 if 开放.首令牌毫秒 is not None else 流首
            模型毫秒=自身.模型毫秒+max(0,时刻-开放.起始毫秒)
            if 首令牌 is None:
                return 替换(自身,模型毫秒=模型毫秒,打开步骤=None)
            首令牌毫秒=自身.首令牌毫秒+max(0,首令牌-开放.起始毫秒)
            首令牌步数=自身.首令牌步数+1
            #用量是提供方线协议原样字典；没报输出令牌或报的不是非负有限数时不解码
            用量=数据['usage'] if 'usage' in 数据 else None
            输出=None
            if isinstance(用量,dict) and 'outputTokens' in 用量:
                候选=用量['outputTokens']
                if not isinstance(候选,bool) and 是否有限数(候选) and 候选>=0:
                    输出=int(候选)
            if 输出 is None:
                return 替换(自身,模型毫秒=模型毫秒,首令牌毫秒=首令牌毫秒,
                    首令牌步数=首令牌步数,打开步骤=None)
            return 替换(自身,模型毫秒=模型毫秒,首令牌毫秒=首令牌毫秒,
                首令牌步数=首令牌步数,解码毫秒=自身.解码毫秒+max(0,时刻-首令牌),
                解码令牌=自身.解码令牌+输出,打开步骤=None)

        #工具派发记下时刻，结果回来时结算并摘掉这次调用
        if 类型=='tool/call':
            return 替换(自身,待处理调用=自身.待处理调用.记录(数据['callId'],时刻))
        if 类型=='tool/result':
            消息=数据['message'] if 'message' in 数据 else None
            来源=消息['source'] if isinstance(消息,dict) and 'source' in 消息 else {}
            调用标识=来源['callId'] if 'callId' in 来源 else None
            派发时刻=自身.待处理调用.获取派发时刻(调用标识)
            if 派发时刻 is None:
                return 自身
            return 替换(自身,工具毫秒=自身.工具毫秒+max(0,时刻-派发时刻),
                待处理调用=自身.待处理调用.移除(调用标识))

        #步骤结束累计回合，回合结束清掉还没回来的调用
        if 类型=='step/end':
            回合=数据['turn'] if 'turn' in 数据 else None
            回合计数=自身.轮次 if 自身.末轮次==回合 else 自身.轮次+1
            return 替换(自身,轮次=回合计数,步数=自身.步数+1,末轮次=回合,打开步骤=None)
        if 类型=='turn/end':
            if 自身.待处理调用.是否为空():
                return 自身
            return 替换(自身,待处理调用=在途调用())
        return 自身


################################ 投影登记 ################################
class 会话统计投影:
    'sessionStats 单元的登记描述：状态在注册表边界是检查点字典'
    @staticmethod
    def 初态(会话头:dict)->dict:
        '折叠初始状态。会话头不参与初值'
        return 会话统计状态().转字典()

    @staticmethod
    def 应用(状态:dict,事件:会话事件)->dict:
        '折进一条事件；状态没变就交回同一份检查点，变更馈送按引用判定'
        当前=会话统计状态.从原始(状态)
        下一=当前.折进(事件)
        return 状态 if 下一 is 当前 else 下一.转字典()

    @staticmethod
    def 视图(状态:dict)->dict:
        '公开视图是 totals 子集'
        return 会话统计状态.从原始(状态).成视图()

    @classmethod
    def 定义(类)->投影定义:
        '交给会话投影注册表的登记描述'
        return 投影定义('sessionStats',1,None,类.初态,类.应用,类.视图)

会话统计投影定义=会话统计投影.定义()
