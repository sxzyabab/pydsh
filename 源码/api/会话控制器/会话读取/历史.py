'冷会话历史分页与 live 事件源'
from __future__ import annotations
lazy import threading
lazy from collections import deque
lazy from collections.abc import Callable as 可调用
lazy from dataclasses import dataclass as 数据类
lazy from typing import TYPE_CHECKING as 仅类型检查
lazy from ....内核.会话 import 表面查询工具
lazy from ....基础设施.通用工具 import 是否整值数
lazy from ....会话检索.会话查询 import 会话不存在
lazy from ..异常 import 远程错误
lazy from .助手流 import 会话助手流累加器
if 仅类型检查:
    from ....依赖.cordis import 上下文
    from ....内核.会话 import 会话,会话事件
    from ....会话检索.会话查询 import 会话观测

__all__=['会话地址','子智能体地址','会话地址工具','历史分页工具','会话历史控制器']

默认最大消息数=50
消息类型=frozenset(['user/message','assistant/message'])

@数据类(frozen=True)
class 会话地址:
    '普通会话的耐久地址'
    会话标识:str

    def 标识(自身)->str:
        '地址指向的会话标识'
        return 自身.会话标识

    def 校验(自身,头:dict,继承事件数:int,投影:dict|None):
        '普通地址拒绝落在子智能体会话上'
        if 'origin' in 头 and 头['origin']=='subagent':
            raise 远程错误('session/agent-busy','子智能体会话需要其持久父地址',{
                'reason':'对此子会话请使用子智能体投递',
            })

    def 拒绝未找到(自身):
        '按普通会话地址报未找到'
        raise 远程错误('session/not-found',f'找不到会话 "{自身.会话标识}"',{
            'sessionId':自身.会话标识,
        })

@数据类(frozen=True)
class 子智能体地址:
    '直接子智能体的耐久地址'
    父会话标识:str
    子会话标识:str
    模式:str|None=None

    def 标识(自身)->str:
        '地址指向的会话标识'
        return 自身.子会话标识

    def 校验(自身,头:dict,继承事件数:int,投影:dict|None):
        '子地址核对父体、描述符和模式'
        #子地址核对父会话；描述符损坏、未就绪或模式不符分别拒绝
        if ('origin' not in 头 or 头['origin']!='subagent'
            or 'parentSession' not in 头 or 头['parentSession']!=自身.父会话标识):
            raise 远程错误('subagent/unauthorized','子智能体不属于给出的父体',{
                'childSessionId':自身.子会话标识,
            })
        身份=None
        有子键=投影 is not None and 'values' in 投影 and 'subagent' in 投影['values']
        if 有子键:
            身份=投影['values']['subagent']
        if 有子键 and 身份 is None:
            raise 远程错误('subagent/catalog-diagnostic','子智能体描述符已损坏',{
                'parentSessionId':自身.父会话标识,
                'childSessionId':自身.子会话标识,
                'reason':'corrupt',
            })
        if 身份 is None or (身份['seq'] if 'seq' in 身份 else -1)<继承事件数:
            raise 远程错误('subagent/catalog-diagnostic','子智能体描述符不可用',{
                'parentSessionId':自身.父会话标识,
                'childSessionId':自身.子会话标识,
                'reason':'unsupported',
            })
        if (身份['mode'] if 'mode' in 身份 else None)!=自身.模式:
            raise 远程错误('subagent/unauthorized','子智能体模式与给出的地址不一致',{
                'childSessionId':自身.子会话标识,
            })

    def 拒绝未找到(自身):
        '按子智能体地址报不可用'
        raise 远程错误('subagent/not-found','子智能体不可用',{
            'parentSessionId':自身.父会话标识,
            'childSessionId':自身.子会话标识,
        })

class 会话地址工具:
    '会话耐久地址的边界解析工具'

    @staticmethod
    def 解析(原始:object)->会话地址|子智能体地址:
        '把线协议地址字典校验成对应地址对象'
        if not isinstance(原始,dict):
            raise 远程错误('gateway/bad-request','会话地址必须是对象',{})
        种类=原始['kind'] if 'kind' in 原始 else None
        if 种类=='session':
            会话标识=原始['sessionId'] if 'sessionId' in 原始 else None
            if not isinstance(会话标识,str) or len(会话标识)==0:
                raise 远程错误('gateway/bad-request','会话地址缺少 sessionId',{})
            return 会话地址(会话标识)
        if 种类=='subagent':
            父会话标识=原始['parentSessionId'] if 'parentSessionId' in 原始 else None
            子会话标识=原始['childSessionId'] if 'childSessionId' in 原始 else None
            if not isinstance(父会话标识,str) or len(父会话标识)==0 or not isinstance(子会话标识,str) or len(子会话标识)==0:
                raise 远程错误('gateway/bad-request','子智能体地址缺少父子会话标识',{})
            模式=原始['mode'] if 'mode' in 原始 else None
            if 模式 is not None and not isinstance(模式,str):
                raise 远程错误('gateway/bad-request','子智能体地址的 mode 必须是字符串',{})
            return 子智能体地址(父会话标识,子会话标识,模式)
        raise 远程错误('gateway/bad-request','会话地址种类无法识别',{})

class 历史分页工具:
    '历史分页、请求校验与线记录的纯转换工具'

    @staticmethod
    def 下一序号前游标(下一序号:int)->int:
        '跟随和助手流用的排他上界'
        return -1 if 下一序号==0 else 下一序号-1

    @staticmethod
    def 线上助手流帧(帧:dict,耐久游标:int)->dict:
        '把助手流帧收成线上形状，开始帧补上当时的游标。帧为 dict'
        if 帧['type']=='start':
            结果=dict(帧)
            结果['startedAfterSeq']=耐久游标
            return 结果
        if 帧['type']=='end':
            return dict(帧)
        结果=dict(帧)
        结果['chunk']=帧['chunk']
        return 结果

    @staticmethod
    def 投影块(快照:dict)->dict:
        '给控制流和开场快照用的投影块。快照为 dict'
        return {'asOfSeq':快照['asOfSeq'],'values':快照['values']}

    @staticmethod
    def 校验分页请求(请求:dict):
        'throughSeq、beforeSeq、maxMessages 必须是整数'
        含末=请求['throughSeq'] if 'throughSeq' in 请求 else None
        if not 是否整值数(含末) or 含末<-1:
            raise 远程错误('gateway/bad-request','throughSeq 必须是大于等于 -1 的整数',{})
        向前=请求['beforeSeq'] if 'beforeSeq' in 请求 else None
        if 向前 is not None and (not 是否整值数(向前) or 向前<0):
            raise 远程错误('gateway/bad-request','beforeSeq 必须是非负整数',{})
        最大=请求['maxMessages'] if 'maxMessages' in 请求 else None
        if 最大 is not None and (not 是否整值数(最大) or 最大<=0):
            raise 远程错误('gateway/bad-request','maxMessages 必须是正整数',{})

    @staticmethod
    def 校验跟随请求(请求:dict):
        'maxMessages 给出时必须是正整数'
        最大=请求['maxMessages'] if 'maxMessages' in 请求 else None
        if 最大 is not None and (not 是否整值数(最大) or 最大<=0):
            raise 远程错误('gateway/bad-request','maxMessages 必须是正整数',{})

    @staticmethod
    def 分页预算(请求:dict)->int:
        '请求给出的最大消息数，缺省用默认值'
        return 请求['maxMessages'] if 'maxMessages' in 请求 and 请求['maxMessages'] is not None else 默认最大消息数

    @staticmethod
    def 分页(事件列表:list,向前序号:int|None,最大消息数:int,含末游标:int|None=None)->tuple:
        '按消息计页，满页时从该组最早的来源序号切开'
        if 含末游标 is None:
            含末游标=事件列表[-1].序号 if len(事件列表)>0 else -1
        终点=min(含末游标+1,向前序号 if 向前序号 is not None else 含末游标+1)
        if 终点<0:
            终点=0
        计数=0
        切口=0
        for 下标 in range(终点-1,-1,-1):
            事件=事件列表[下标]
            if 事件.类型 not in 消息类型 or not 表面查询工具.是否追加表面事件(事件):
                continue
            计数+=1
            组起点=事件.序号
            来源列表=事件.来源
            if 来源列表 is not None:
                for 来源序号 in 来源列表:
                    if 来源序号<组起点:
                        组起点=来源序号
            if 计数>=最大消息数:
                切口=组起点
                break
        return tuple(事件列表[切口:终点]),切口>0

    @staticmethod
    def 条目于(事件:会话事件)->dict:
        '分页和跟随共用的事件外壳'
        return {'type':'event','event':事件.转字典()}

    @staticmethod
    def 页记录(事件列表:list)->list:
        '编码一页有界逻辑页'
        return [历史分页工具.条目于(事件) for 事件 in 事件列表]

class 会话历史控制器:
    '实现冷安全 history 操作'

    def __init__(自身,上下文:上下文,晋升:可调用):
        '保存晋升回调并订阅助手流'
        自身._上下文=上下文
        自身._晋升=晋升
        自身._关闭关注者集合=set()
        自身._助手流表={}
        #助手流按会话累加；智能体拆除时丢掉，宿主拆除时关掉跟随
        def 助手流帧(*参数:object):
            '把助手流帧折进该会话的累加器。作用域派发为 (载体, 载荷)'
            载荷=参数[-1] if 参数 else None
            if not isinstance(载荷,dict):
                return
            智能体=载荷['agent'] if 'agent' in 载荷 else None
            帧=载荷['frame'] if 'frame' in 载荷 else None
            if 智能体 is None or 帧 is None:
                return
            会话=智能体.session
            标识=会话.id
            流=自身._助手流表[标识] if 标识 in 自身._助手流表 else None
            if 流 is None:
                流=会话助手流累加器()
                自身._助手流表[标识]=流
            流.接受帧(帧,历史分页工具.下一序号前游标(会话.seq))
        def 智能体拆除(*参数:object):
            '智能体拆除时丢掉它的累加器'
            载荷=参数[-1] if 参数 else None
            if not isinstance(载荷,dict):
                return
            智能体=载荷['agent'] if 'agent' in 载荷 else None
            if 智能体 is None:
                return
            自身._助手流表.pop(智能体.session.id,None)
        def 拆除历史():
            '宿主拆除时关掉全部跟随'
            自身._拆除()
        上下文.监听('agent/assistant-stream',助手流帧)
        上下文.监听('agent/disposed',智能体拆除)
        上下文.副作用(拆除历史,'session-controller.history')

    def _拆除(自身):
        '关闭全部 follower'
        for 关闭 in list(自身._关闭关注者集合):
            关闭()
        自身._关闭关注者集合.clear()

    def 读取历史页(自身,请求:dict,信号:object)->dict:
        '读一页消息对齐历史。请求为 dict'
        历史分页工具.校验分页请求(请求)
        含末=请求['throughSeq']
        含末游标=-1 if 含末==-1 else 含末
        向前=请求['beforeSeq'] if 'beforeSeq' in 请求 else None
        地址=会话地址工具.解析(请求['address'])
        源=自身._获取源(地址,信号,False)
        try:
            源日志=list(源.事件)
            源游标=源日志[-1].序号 if len(源日志)>0 else -1
            if 含末游标>源游标:
                raise 远程错误(
                    'gateway/bad-request',
                    f'会话页直到序号 {含末游标} 已超过游标 {源游标}',
                    {},
                )
            if 含末游标>=0 and (含末游标>=len(源日志) or 源日志[含末游标].序号!=含末游标):#序号对不上下标就是日志有洞
                raise 远程错误('gateway/internal',f'会话日志不包含直到序号 {含末游标}',{})
            页事件,页有更多=历史分页工具.分页(
                源日志,
                向前,
                历史分页工具.分页预算(请求),
                含末游标,
            )
            return {'records':历史分页工具.页记录(页事件),'hasMore':页有更多}
        finally:
            源.关闭()

    def 跟随会话(自身,请求:dict,信号:object):
        '先交开场快照，再跟随追加事件。请求为 dict'
        历史分页工具.校验跟随请求(请求)
        地址=会话地址工具.解析(请求['address'])
        目标=地址.标识()
        缓冲=deque()
        快照游标=None
        助手流序数=0
        唤醒=threading.Event()
        已关闭=False
        def 关闭():
            '关闭本 follower'
            nonlocal 已关闭
            已关闭=True
            唤醒.set()
        自身._关闭关注者集合.add(关闭)
        def 会话事件(派发对象:object,会话:会话,事件:会话事件):
            '只把目标会话的事件放进缓冲'
            if 会话.id!=目标:
                return
            缓冲.append({'type':'event','event':事件})
            唤醒.set()
        def 会话创建(派发对象:object,会话:会话):
            '观测期间若会话创建，把尚未进入快照的后缀补进缓冲。逆序头插是为了保持原顺序'
            if 会话.id!=目标:
                return
            起点=会话.firstLiveSeq if 快照游标 is None else 快照游标+1
            后缀=list(会话.snapshotEvents(起点))
            for 下标 in range(len(后缀)-1,-1,-1):
                缓冲.appendleft({'type':'event','event':后缀[下标]})
            唤醒.set()
        def 助手流(*参数:object):
            '目标会话的助手流帧附上序号后进入缓冲'
            nonlocal 助手流序数
            载荷=参数[-1] if 参数 else None
            if not isinstance(载荷,dict):
                return
            智能体=载荷['agent'] if 'agent' in 载荷 else None
            帧=载荷['frame'] if 'frame' in 载荷 else None
            if 智能体 is None or 帧 is None or 智能体.session.id!=目标:
                return
            助手流序数+=1
            缓冲.append({
                'type':'assistant-stream',
                'frame':历史分页工具.线上助手流帧(帧,历史分页工具.下一序号前游标(智能体.session.seq)),
                'ordinal':助手流序数,
            })
            唤醒.set()
        #先挂上监听再取观测，免得观测期间的事件丢掉
        卸事件=自身._上下文.监听('session/event',会话事件)
        卸创建=自身._上下文.监听('session/created',会话创建)
        卸助手=None
        if 'assistantStream' in 请求 and 请求['assistantStream'] is True:
            卸助手=自身._上下文.监听('agent/assistant-stream',助手流)
        try:
            源=自身._获取源(地址,信号,True)
            try:
                事件列表=list(源.事件)
                游标=源.游标
                快照游标=游标
                页事件,页有更多=历史分页工具.分页(
                    事件列表,
                    None,
                    历史分页工具.分页预算(请求),
                )
                助手基线=None
                if 'assistantStream' in 请求 and 请求['assistantStream'] is True:
                    累加=自身._助手流表[目标] if 目标 in 自身._助手流表 else None
                    助手基线=累加.读取快照() if 累加 is not None else {'revision':0}
                助手流序数切=助手流序数
                开场={
                    'type':'snapshot',
                    'header':dict(源.会话头),
                    'cursor':游标,
                    'records':历史分页工具.页记录(页事件),
                    'hasMore':页有更多,
                    'projections':(
                        {'asOfSeq':游标,'values':{}}
                        if 源.投影 is None
                        else 历史分页工具.投影块(源.投影)
                    ),
                }
                if 助手基线 is not None:
                    开场['assistantStream']=助手基线
                yield 开场
                if isinstance(地址,会话地址) and 源.来源=='prepared':
                    晋升=源.保留()
                    try:
                        自身._晋升(晋升)
                    except BaseException:
                        晋升.关闭()#激活没发出去就关掉保留的观测
                        raise#原样
                #按序号往外送；助手流只送开场切点之后的帧
                下一偏移=游标+1
                while not 已关闭:
                    项=缓冲.popleft() if 缓冲 else None
                    if 项 is None:
                        唤醒.clear()
                        if len(缓冲)>0 or 已关闭:#清空后可能已有项或已关闭
                            continue
                        唤醒.wait(0.05)
                        continue
                    if 项['type']=='assistant-stream':
                        if 项['ordinal']>助手流序数切:
                            yield {'type':'assistant-stream','frame':项['frame']}
                        continue
                    期望=下一偏移
                    事件=项['event']
                    if 事件.序号<期望:
                        continue
                    if 事件.序号!=期望:
                        raise 远程错误('gateway/internal',f'会话事件流跳过了序号 {期望}',{})
                    下一偏移=下一偏移+1
                    yield 历史分页工具.条目于(事件)
            finally:
                源.关闭()
        finally:
            自身._关闭关注者集合.discard(关闭)
            卸创建()
            卸事件()
            if 卸助手 is not None:
                卸助手()

    def _获取源(自身,地址:会话地址|子智能体地址,信号:object,带投影:bool)->会话观测:
        '按地址取观测'
        会话标识=地址.标识()
        投影模式='all' if 带投影 or isinstance(地址,子智能体地址) else 'none'
        try:
            观测=自身._上下文.sessionQuery.observeSession(会话标识,{
                'projectionMode':投影模式,
            })
        except 会话不存在:
            地址.拒绝未找到()
        头=观测.会话头
        if 'cwd' not in 头 or 头['cwd'] is None:#没有 cwd 的头按未找到拒绝
            观测.关闭()
            地址.拒绝未找到()
        try:
            地址.校验(
                头,
                观测.继承事件数,
                观测.投影,
            )
        except BaseException:
            观测.关闭()
            raise#原样
        return 观测
