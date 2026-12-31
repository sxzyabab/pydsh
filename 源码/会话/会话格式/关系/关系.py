'强制的原生 v4 关系；不完整尾部保留其开放事务'
from __future__ import annotations
lazy from dataclasses import dataclass as 数据类,replace
lazy from ....基础设施.通用工具 import 紧凑json编码#重试键
lazy from ..异常 import 会话格式错误
lazy from ..json import 十进制序号模式,会话格式json工具

@数据类(frozen=True)
class 工具调用:
    '已公布、尚未结算的一次工具调用'
    名称:object#模型给出的工具名与参数是外来 JSON 值，形态由上游决定
    参数:object
    已启动:bool

@数据类(frozen=True)
class 分发登记:
    '一次 PTC 分发的载荷与是否已结算'
    数据:dict#事件载荷原样保留，属于跨线数据
    已结算:bool

@数据类(frozen=True)
class 开放压缩:
    '一次尚未结束的压缩'
    标识:str
    命令:str|None#compaction/start 可能不带 sourceCommandId
    回合:int|None#无回合所有者的压缩记为 None
    序号:int
    已摘要:bool

__all__=[
    '表面类型','步骤事件类型','关系类型','未启动文本',
    '断言v4生命周期关系','关系状态',
]

表面类型=frozenset(['system/message','user/message','developer/message','assistant/message','tool/result'])
步骤事件类型=frozenset(['system/message','developer/message','assistant/attempt'])
关系类型=frozenset([
    *表面类型,*步骤事件类型,'turn/start','turn/end','step/start','step/end',
    'tool/call','request/header','request/context','tool/ptc-dispatch-start','tool/ptc-dispatch',
    'llm/retry','llm/retry-started','session/title','session/title-llm-request','command/run',
    'command/done','compaction/start','compaction/summary','compaction/end','compaction/prune','session/end-seed',
])
未启动文本='这次工具调用在 Harness 把它记为已开始之前被打断了。如果仍然需要，请重试。'

def 断言v4生命周期关系(产物:dict,已知事件类型:object):
    '校验原生 V4 生命周期与归属事实，不改写任何事件'
    状态=关系状态(产物,已知事件类型)
    for 事件 in 产物['events']:
        状态.接纳(事件)

class 关系状态:
    '一份原生产物的生命周期状态；各次读取互不保留'

    def __init__(自身,产物:dict,已知事件类型:object):
        '记下产物并预计算被结束种子切断的压缩'
        自身.产物=产物
        自身.已知事件类型=已知事件类型
        自身.回合=None
        自身.步骤=None
        自身.下一回合=1
        自身.下一步骤=1
        自身.提供方=None
        自身.表面=[]
        自身.受保护头=None
        自身.压缩=None
        自身.工具={}
        自身.分发={}
        自身.重试=[]
        自身.启动重试键=set()
        自身.命令=set()
        自身.孤儿压缩=set()
        起点=None
        for 事件 in 产物['events']:
            if 事件['type'] not in 已知事件类型:
                continue
            if 事件['type']=='compaction/start':
                起点=事件['seq']
            if 事件['type']=='compaction/end':
                起点=None
            if 事件['type']=='session/end-seed':#结束种子切断
                if 起点 is not None:
                    自身.孤儿压缩.add(起点)
                起点=None

    def 要求回合(自身,类型:str):
        '当前须有开放回合'
        if 自身.回合 is None:
            raise 会话格式错误(类型+' 不在一个打开的回合内')

    def 要求步骤(自身,事件:dict,数据:dict):
        '事件须匹配当前开放回合与步骤'
        if 自身.回合 is None or 自身.步骤 is None or 数据.get('turn')!=自身.回合 or 数据.get('step')!=自身.步骤:
            raise 会话格式错误(事件['type']+' 与打开的回合和步骤不符')

    def 关闭工具(自身,类型:str):
        '步骤或回合结束时不得留下未结算工具调用'
        if len(自身.工具)!=0:
            raise 会话格式错误(f'{类型} 留下了未解决的工具调用 {next(iter(自身.工具))}')
        自身.工具.clear()

    def 开发者(自身,事件:dict,数据:dict):
        '校验 tool-addition 指向先前请求头中恰好一条完整工具定义'
        if 'headerSeq' not in 数据:
            return
        头序号=会话格式json工具.要求更早序号(数据['headerSeq'],事件['seq'],'developer/message headerSeq')
        头事件=自身.产物['events'][头序号] if 头序号<len(自身.产物['events']) else None
        if 头事件 is None or 头事件.get('type')!='request/header':
            raise 会话格式错误('developer/message 的 headerSeq 必须引用更早的 request/header')
        if 头事件['type'] not in 自身.已知事件类型:
            raise 会话格式错误('developer/message 的 headerSeq 必须引用已知的 request/header')
        工具列表=会话格式json工具.要求对象(会话格式json工具.要求对象(头事件.get('data'),'request/header data').get('header'),'request header').get('tools')
        内容=会话格式json工具.要求数组(会话格式json工具.要求对象(数据.get('message'),'developer message').get('content'),'developer content')
        for 内容项 in 内容:
            if not isinstance(内容项,dict) or 内容项.get('type')!='tool-addition':
                continue
            工具名=内容项.get('toolName')
            定义列表=[工具 for 工具 in 工具列表 if isinstance(工具,dict) and 工具.get('name')==工具名] if isinstance(工具列表,list) else []
            if len(定义列表)!=1:
                raise 会话格式错误(f'developer/message 的 tool-addition「{工具名}」在 headerSeq {头序号} 中必须恰好对应一个工具')
            定义=定义列表[0]
            if not isinstance(定义.get('description'),str) or not isinstance(定义.get('parameters'),dict):
                raise 会话格式错误(f'developer/message 的 tool-addition「{工具名}」在 headerSeq {头序号} 中必须有完整的工具定义')

    def 折叠表面(自身,事件:dict):
        '按 append/replace 维护当前表面'
        if 事件['type'] not in 表面类型:
            return
        if 事件['type']=='system/message' and len(自身.表面)>0 and 自身.受保护头 is None:
            raise 会话格式错误('system/message 需要受保护的第一条表面头')
        if 事件.get('surfaceOp')=='append':
            if 事件['type']=='system/message' and len(自身.表面)==0:
                自身.受保护头=事件['seq']
            自身.表面.append(事件['seq'])
            return
        操作=会话格式json工具.要求对象(事件.get('surfaceOp'),事件['type']+' surfaceOp')
        起序号=会话格式json工具.要求更早序号(操作.get('startSeq'),事件['seq'],'replacement start')
        止序号=会话格式json工具.要求更早序号(操作.get('endSeq'),事件['seq'],'replacement end')
        起点下标=自身.表面.index(起序号) if 起序号 in 自身.表面 else -1
        终点下标=自身.表面.index(止序号) if 止序号 in 自身.表面 else -1
        if 起点下标<0 or 终点下标<起点下标:
            raise 会话格式错误(事件['type']+' 的替换范围不在当前表面上')
        移除=自身.表面[起点下标:终点下标+1]
        溯源=会话格式json工具.要求数组(事件.get('sourceEventSeqs'),'replacement sourceEventSeqs')
        if any(序号 not in 溯源 for 序号 in 移除):
            raise 会话格式错误('replacement 的 sourceEventSeqs 漏掉了一个被遮蔽的表面节点')
        if 自身.受保护头 is not None and 自身.受保护头 in 移除:
            if 事件['type']!='system/message' or len(移除)!=1:#须恰好系统头
                raise 会话格式错误('表面替换不能遮蔽受保护的系统头')
            自身.受保护头=事件['seq']
        自身.表面[起点下标:终点下标+1]=[事件['seq']]

    def 工具关系(自身,事件:dict,数据:dict):
        '校验 tool-call / tool/result 与已公布调用的对应'
        if 事件['type']=='tool/result' and 事件.get('surfaceOp')!='append':#替换结果只要求回合
            自身.要求回合(事件['type'])
            return
        自身.要求步骤(事件,数据)
        if 事件['type']=='assistant/message':
            消息=会话格式json工具.要求对象(数据.get('message'),'assistant message')
            for 内容项 in 会话格式json工具.要求数组(消息.get('content'),'assistant content'):
                内容块=会话格式json工具.要求对象(内容项,'assistant content block')
                if 内容块.get('type')!='tool-call':
                    continue
                标识=会话格式json工具.要求字符串(内容块.get('id'),'tool call id',True)
                if 标识 in 自身.工具:
                    raise 会话格式错误('assistant/message 重复了已公布的工具调用 '+标识)
                自身.工具[标识]=工具调用(内容块.get('name'),内容块.get('arguments'),False)
            return
        消息=会话格式json工具.要求对象(数据.get('message'),'tool result message') if 事件['type']=='tool/result' else None
        标识=会话格式json工具.要求字符串(数据.get('callId') if 消息 is None else 消息.get('toolCallId'),'tool call id',True)
        待定=自身.工具.get(标识)
        if 待定 is None:
            raise 会话格式错误(事件['type']+' '+标识+' 没有已公布的工具生命周期')
        if 消息 is None:
            if 待定.已启动 or 待定.名称!=数据.get('name') or 待定.参数!=数据.get('arguments'):
                raise 会话格式错误('tool/call '+标识+' 与已公布的工具调用不符')
            自身.工具[标识]=replace(待定,已启动=True)
        else:
            if (not 待定.已启动) and (not 自身.未启动修复(事件,数据,消息,标识)):
                raise 会话格式错误('tool/result '+标识+' 不是精确的 TOOL_NOT_STARTED 修复')
            del 自身.工具[标识]

    def 派发(自身,事件:dict,数据:dict):
        '校验 PTC 分发起止与根/父调用标识'
        自身.要求回合(事件['type'])
        标识=会话格式json工具.要求字符串(数据.get('subCallId'),'PTC subCallId',True)
        根调用=会话格式json工具.要求字符串(数据.get('rootCallId'),'PTC rootCallId',True)
        父调用=会话格式json工具.要求字符串(数据.get('parentCallId'),'PTC parentCallId',True)
        既有分发=自身.分发.get(标识)
        if 既有分发 is not None and 既有分发.数据.get('rootCallId')!=根调用:
            raise 会话格式错误('PTC 分发改变了它的 rootCallId')
        if 父调用!=根调用:
            父项=自身.分发.get(父调用)
            if 父项 is None or 父项.数据.get('rootCallId')!=根调用:
                raise 会话格式错误('PTC 的 parentCallId 不属于 rootCallId')
        if 事件['type']=='tool/ptc-dispatch-start':
            if 既有分发 is not None:
                raise 会话格式错误('PTC 分发重复了 subCallId')
            自身.分发[标识]=分发登记(数据,False)
            return
        if 既有分发 is None or 既有分发.已结算:
            raise 会话格式错误('PTC 分发没有唯一的开始')
        for 键名 in ('rootCallId','parentCallId','name','arguments'):
            if 既有分发.数据.get(键名)!=数据.get(键名):
                raise 会话格式错误('PTC 分发与它的开始不符')
        自身.分发[标识]=replace(既有分发,已结算=True)

    def 重试关系(自身,事件:dict,数据:dict):
        '校验调度与启动重试键的坐标与序号'
        #启动事件必须配上同坐标的先前调度，且同一键只启动一次
        标识=会话格式json工具.要求字符串(数据.get('retryId'),'retryId',True)
        次数=会话格式json工具.会话格式计数(数据.get('retry'),'retry')
        if 事件['type']=='llm/retry-started':
            配对调度=None
            for 项 in 自身.重试:
                if 项.get('retryId')==标识 and 项.get('retry')==次数:
                    配对调度=项
                    break
            if 配对调度 is None:
                raise 会话格式错误('llm/retry-started 没有配上先前已排定的尝试')
            if 配对调度.get('turn')!=数据.get('turn') or 配对调度.get('step')!=数据.get('step'):
                raise 会话格式错误('llm/retry-started 改变了已排定的坐标')
            重试键=紧凑json编码([标识,次数])
            if 重试键 in 自身.启动重试键:
                raise 会话格式错误('llm/retry-started 重复了一次已排定的尝试')
            自身.启动重试键.add(重试键)
            return

        #新调度的次数必须接上同一策略链，retryId 在链上保持不变
        if 自身.回合 is None or 数据.get('turn')!=自身.回合 or 数据.get('step')!=(自身.步骤 if 自身.步骤 is not None else 自身.下一步骤-1):
            raise 会话格式错误('llm/retry 与当前回合和步骤不符')
        if 数据.get('provider')!=自身.提供方:
            raise 会话格式错误('llm/retry 的提供方与打开的 request/header 不符')
        先前=None
        for 项 in reversed(自身.重试):
            if all(项.get(键名)==数据.get(键名) for 键名 in ('turn','step','provider','policyKey')):
                先前=项
                break
        期望=1 if 先前 is None else 会话格式json工具.会话格式计数(先前.get('retry'),'prior retry')+1
        if 次数!=期望:
            raise 会话格式错误('llm/retry 跳过了策略尝试序列')
        if (先前 is None and any(项.get('retryId')==标识 for 项 in 自身.重试)) or (先前 is not None and 先前.get('retryId')!=标识):
            raise 会话格式错误('llm/retry 在每条策略链上必须保持同一个 retryId')
        自身.重试.append(数据)

    def 压缩关系(自身,事件:dict,数据:dict):
        '校验压缩起止、摘要与遮蔽跨度'
        if 事件['type']=='compaction/prune' or 事件['type']=='compaction/summary':
            自身.跨度(事件,数据)
        if 事件['type']=='compaction/prune':
            return
        if 事件['type']=='compaction/start':
            if 自身.压缩 is not None:
                raise 会话格式错误('compaction/start 与一个打开的压缩重叠')
            所有者=None if ('turn' in 数据 and 数据['turn'] is None) else 会话格式json工具.会话格式计数(数据.get('turn'),'compaction turn')
            if 所有者!=自身.回合:
                raise 会话格式错误('compaction/start 与打开的回合不符')
            自身.压缩=开放压缩(会话格式json工具.要求字符串(数据.get('compactionId'),'compactionId',True),数据.get('sourceCommandId'),所有者,事件['seq'],False)
            return
        当前=自身.压缩所有者(数据,事件['type'])
        if 当前.回合!=自身.回合:
            raise 会话格式错误(事件['type']+' 与打开的回合不符')
        if 事件['type']=='compaction/summary':
            if 当前.已摘要:
                raise 会话格式错误('compaction/summary 重复了')
            自身.压缩=replace(当前,已摘要=True)
        else:
            if 数据.get('turn')!=当前.回合:
                raise 会话格式错误('compaction/end 改变了它所属的回合')
            if 'error' not in 数据 and not 当前.已摘要:
                raise 会话格式错误('成功的 compaction/end 必须有一条摘要')
            自身.压缩=None

    def 压缩所有者(自身,数据:dict,主语:str)->开放压缩:
        '要求存在匹配的 compaction/start'
        if 自身.压缩 is None or 自身.压缩.标识!=数据.get('compactionId') or 自身.压缩.命令!=数据.get('sourceCommandId'):
            raise 会话格式错误(主语+' 没有匹配的 compaction/start')
        return 自身.压缩

    def 跨度(自身,事件:dict,数据:dict):
        '遮蔽序号须恰好为当前表面一段'
        范围=会话格式json工具.要求对象(数据.get('shadowedRange'),'compaction shadowedRange')
        起序号=会话格式json工具.要求更早序号(范围.get('start'),事件['seq'],'compaction range start')
        止序号=会话格式json工具.要求更早序号(范围.get('end'),事件['seq'],'compaction range end')
        起点下标=自身.表面.index(起序号) if 起序号 in 自身.表面 else -1
        终点下标=自身.表面.index(止序号) if 止序号 in 自身.表面 else -1
        序号列表=会话格式json工具.要求数组(数据.get('shadowedSeqs'),'compaction shadowedSeqs')
        if 起点下标<0 or 终点下标<起点下标 or 自身.表面[起点下标:终点下标+1]!=序号列表:
            raise 会话格式错误(事件['type']+' 的 shadowedSeqs 没有精确点名当前表面的一段')
        if 自身.受保护头 is not None and 自身.受保护头 in 序号列表:
            raise 会话格式错误('压缩不能遮蔽受保护的系统头')

    def 接纳(自身,事件:dict):
        '按类型折叠生命周期事实'
        #未知类型或非关系事件不解释
        if 事件['type'] not in 自身.已知事件类型 or 事件['type'] not in 关系类型:
            return
        数据=会话格式json工具.要求对象(事件.get('data'),事件['type'])
        if 事件['type'] in 步骤事件类型:
            自身.要求步骤(事件,数据)

        #回合边界不能跨过仍开放、且没被结束种子切断的压缩
        if 事件['type'].startswith('turn/') and 自身.压缩 is not None and 自身.压缩.序号 not in 自身.孤儿压缩:
            raise 会话格式错误(事件['type']+' 跨过了一个打开的压缩')
        自身.折叠表面(事件)

        #按事件类型改回合、工具、分发、重试、命令与压缩
        类型=事件['type']
        if 类型=='turn/start':
            if 自身.回合 is not None or 数据.get('turn')!=自身.下一回合:
                raise 会话格式错误('turn/start 没有打开预期的回合')
            自身.回合=自身.下一回合
            自身.下一步骤=1
            自身.工具.clear()
        elif 类型=='turn/end':
            if 自身.回合 is None or 数据.get('turn')!=自身.回合 or 自身.步骤 is not None:
                raise 会话格式错误('turn/end 与打开的回合不符，或仍有打开的步骤')
            自身.关闭工具(类型)
            自身.回合=None
            自身.下一回合+=1
        elif 类型=='step/start':
            if 自身.回合 is None or 数据.get('turn')!=自身.回合 or 自身.步骤 is not None or 数据.get('step')!=自身.下一步骤:
                raise 会话格式错误('step/start 与打开的回合和下一步骤不符')
            自身.步骤=自身.下一步骤
        elif 类型=='step/end':
            自身.要求步骤(事件,数据)
            自身.关闭工具(类型)
            自身.步骤=None
            自身.下一步骤+=1
        elif 类型 in ('assistant/message','tool/call','tool/result'):
            自身.工具关系(事件,数据)
        elif 类型=='developer/message':
            自身.开发者(事件,数据)
        elif 类型=='request/header':
            自身.要求回合(类型)
            自身.提供方=会话格式json工具.要求对象(会话格式json工具.要求对象(数据.get('header'),'request header').get('config'),'request config').get('provider')
        elif 类型=='request/context':
            自身.要求回合(类型)
        elif 类型 in ('tool/ptc-dispatch-start','tool/ptc-dispatch'):
            自身.派发(事件,数据)
        elif 类型 in ('llm/retry','llm/retry-started'):
            自身.重试关系(事件,数据)
        elif 类型 in ('session/title','session/title-llm-request'):
            自身.标题来源(事件,数据)
        elif 类型=='command/run':
            标识=会话格式json工具.要求字符串(数据.get('commandId'),'commandId',True)
            if 标识 in 自身.命令:
                raise 会话格式错误('command/run 重复了 commandId '+标识)
            自身.命令.add(标识)
        elif 类型=='command/done':
            if 会话格式json工具.要求字符串(数据.get('commandId'),'commandId',True) not in 自身.命令:
                raise 会话格式错误('command/done 没有先前的 command/run')
            if 'sourceEventSeq' in 数据:
                源序号=会话格式json工具.要求更早序号(数据['sourceEventSeq'],事件['seq'],'command sourceEventSeq')
                源事件=自身.产物['events'][源序号] if 源序号<len(自身.产物['events']) else None
                if 数据.get('kind')!='success' or (源事件 is not None and 源事件.get('type') in ('command/run','command/done')):
                    raise 会话格式错误('command/done 的 sourceEventSeq 非法')
        elif 类型 in ('compaction/start','compaction/summary','compaction/end','compaction/prune'):
            自身.压缩关系(事件,数据)
        elif 类型=='user/message':
            来源=会话格式json工具.要求对象(数据.get('source'),'user message source')
            if 事件.get('surfaceOp')!='append' and 来源.get('kind')=='compact-checkpoint':
                自身.压缩所有者(来源,'compaction checkpoint')
        elif 类型=='session/end-seed':
            自身.压缩=None

    def 未启动修复(自身,事件:dict,数据:dict,消息:dict,调用标识:str)->bool:
        '识别规范的 TOOL_NOT_STARTED 修复'
        错误=会话格式json工具.要求对象(数据.get('error'),'not-started error')
        if 错误.get('name')!='ToolNotStartedError' or 错误.get('code')!='TOOL_NOT_STARTED' or 消息.get('isError') is not True or 'sourceEventSeqs' in 事件:
            return False
        标识=会话格式json工具.要求字符串(消息.get('id'),'not-started message id',True)
        if 标识.startswith('forked-tool-result-'+调用标识+'-'):#分叉身份由断言v4分叉结果检查
            return True
        前缀='interrupted-tool-result-'+调用标识+'-'
        后缀=标识[len(前缀):]
        内容=会话格式json工具.要求数组(消息.get('content'),'not-started content')
        首块=内容[0] if len(内容)>0 else None
        匹配=十进制序号模式.fullmatch(后缀)
        return (标识.startswith(前缀) and 匹配 is not None
            and len(内容)==1 and isinstance(首块,dict) and 首块.get('type')=='text'
            and 首块.get('text')==未启动文本)

    def 标题来源(自身,事件:dict,数据:dict):
        '标题消息序号须引用更早的人类 user/message'
        引用=会话格式json工具.要求数组(数据.get('messageSeqs'),'title messageSeqs')
        if 事件['type']=='session/title' and (len(引用)==0)!=(会话格式json工具.要求对象(数据.get('source'),'title source').get('kind')=='user'):#用户标题须空引用
            raise 会话格式错误('session/title 的 messageSeqs 必须且仅在用户标题时为空')
        事件列表=自身.产物['events']
        见过序号=set()
        for 引用值 in 引用:
            序号=会话格式json工具.要求更早序号(引用值,事件['seq'],'title messageSeqs')
            源事件=事件列表[序号] if 序号<len(事件列表) else None
            if (序号 in 见过序号 or 源事件 is None or 源事件.get('type')!='user/message' or 源事件['type'] not in 自身.已知事件类型
                or 会话格式json工具.要求对象(会话格式json工具.要求对象(源事件.get('data'),'title input').get('source'),'title input source').get('kind')!='user'):
                raise 会话格式错误(事件['type']+' 的 messageSeqs 必须引用互不相同的、更早的人类 user/message 事件')
            见过序号.add(序号)
        if 事件['type']!='session/title-llm-request':
            return
        消息列表=会话格式json工具.要求数组(数据.get('messages'),'title messages')
        消息=会话格式json工具.要求对象(消息列表[0] if len(消息列表)>0 else None,'title message')
        内容=会话格式json工具.要求数组(消息.get('content'),'title content')
        首块=内容[0] if len(内容)>0 else None
        if (len(引用)==0 or len(消息列表)!=1 or 消息.get('role')!='user'
            or 会话格式json工具.要求对象(消息.get('source'),'title source').get('kind')!='dsh-session-title-llm'
            or len(内容)!=1 or not isinstance(首块,dict) or 首块.get('type')!='text'):
            raise 会话格式错误('session/title-llm-request 的 messages 没有表示 messageSeqs')
