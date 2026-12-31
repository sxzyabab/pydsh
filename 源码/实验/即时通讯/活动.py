'一个（托管会话，轮次）一条活动，作为 im/activity 发出。来源是助手流的分块、会话日志的轮次与工具事件、错误文本与空闲兜底；子智能体的会话在这里被忽略，渲染器从会话日志看它们'
from __future__ import annotations
lazy from collections.abc import Callable as 可调用
lazy from typing import TYPE_CHECKING as 仅类型检查
lazy import threading
if 仅类型检查:
    from ...依赖.cordis import 上下文
    from ...内核.会话 import 会话事件
lazy from ...基础设施.通用工具 import 当前毫秒

__all__=['活动追踪器','活动预览字符数']

活动预览字符数=2000


class 活动追踪器:
    '为每个托管会话的每一轮发出一条 im/activity'

    def __init__(自身,上下文:上下文,托管:可调用,触发器:可调用):
        '托管与触发器是会话宿主的两个查询'
        自身.上下文=上下文
        自身.托管=托管
        自身.触发器=触发器
        自身.锁=threading.Lock()
        自身.轮次表={}

    def 启动(自身):
        '订阅智能体与会话事件；监听随上下文拆除'
        上下文=自身.上下文
        上下文.监听('session/event',自身.会话事件)
        上下文.监听('agent/assistant-stream',自身.流帧)
        上下文.监听('agent/error',自身.失败)
        上下文.监听('agent/status',自身.状态)
        上下文.监听('agent/disposed',自身.智能体已拆除)

    def 当前(自身,会话标识:str)->dict|None:
        '一个会话最近（或正在）的一轮活动快照；没跟踪过就是 None'
        with 自身.锁:
            轮次=自身.轮次表.get(会话标识)
        return None if 轮次 is None else 活动快照工具.快照(轮次)

    def 运行中(自身,会话标识:str)->bool:
        '会话当前是否有一轮在跑'
        with 自身.锁:
            轮次=自身.轮次表.get(会话标识)
            return 轮次 is not None and 轮次['status']=='running'

    def 会话事件(自身,派发对象:object,会话:object,事件:会话事件):
        '一条托管会话的日志事件（轮次边界与工具调用）'
        种类=事件.类型
        if 种类=='turn/start':
            自身.打开(会话['id'],事件.数据['turn'])
            return
        if 种类=='turn/end':
            自身.结算(会话['id'],事件.数据['turn'],事件.数据['reason'])
            return
        if 种类=='tool/call':
            轮次=自身.打开(会话['id'],事件.数据['turn'])
            if 轮次 is None:
                return
            with 自身.锁:
                轮次['segments'].append({
                    'kind':'tool',
                    'callId':事件.数据['callId'],
                    'name':事件.数据['name'],
                    'args':活动预览工具.预览(事件.数据['arguments']),
                    'status':'running',
                })
            自身.发出(轮次,'tool')
            return
        if 种类!='tool/result':
            return
        轮次=自身.打开(会话['id'],事件.数据['turn'])
        if 轮次 is not None:
            自身.记录结果(轮次,事件.数据['message'].get('toolCallId'),事件.数据['message'].get('content') or [],
                事件.数据['message'].get('isError') is True)

    def 流帧(自身,派发对象:object,载荷:dict):
        '一条在线的助手帧。只有 start 带轮次，分块属于会话已经开的那一轮'
        帧=载荷['frame']
        会话标识=载荷['agent']['session']['id']
        if 帧['type']=='start':
            自身.打开(会话标识,帧['turn'])
            return
        if 帧['type']!='chunk':
            return
        with 自身.锁:
            轮次=自身.轮次表.get(会话标识)
        if 轮次 is None:
            return
        分块=帧['chunk']
        if 分块['type']=='text-delta':
            自身.追加(轮次,'text',分块['text'])
        elif 分块['type']=='reasoning-delta':
            自身.追加(轮次,'reasoning',分块['text'])

    def 失败(自身,派发对象:object,载荷:dict):
        '记下出错那一轮的失败文本；状态由它的 turn/end 原因落定'
        会话标识=载荷['agent']['session']['id']
        with 自身.锁:
            轮次=自身.轮次表.get(会话标识)
            if 轮次 is None or 轮次['turn']!=载荷['turn']:
                return
            轮次['error']=str(载荷['error'])

    def 状态(自身,派发对象:object,载荷:dict):
        '兜底：托管会话在轮次还开着时进了空闲，说明没记到 turn/end'
        if 载荷['status']!='idle':
            return
        会话标识=载荷['agent']['session']['id']
        with 自身.锁:
            轮次=自身.轮次表.get(会话标识)
            if 轮次 is not None and 轮次['status']=='running':
                自身.结束(轮次,'done')

    def 智能体已拆除(自身,派发对象:object,载荷:dict):
        '智能体拆掉后不再保留它的轮次'
        with 自身.锁:
            自身.轮次表.pop(载荷['agent']['session']['id'],None)

    def 追加(自身,轮次:dict,种类:str,增量:str):
        '把一段文本或推理增量并进最后一个同种片段'
        if len(增量)==0:
            return
        with 自身.锁:
            片段表=轮次['segments']
            if len(片段表)>0 and 片段表[-1]['kind']==种类:
                片段表[-1]={'kind':种类,'text':片段表[-1]['text']+增量}
            else:
                片段表.append({'kind':种类,'text':增量})
        自身.发出(轮次,'delta')

    def 记录结果(自身,轮次:dict,callId:object,内容:list,是错误:bool):
        '落定一次工具调用的片段'
        with 自身.锁:
            下标=-1
            for 序号 in range(len(轮次['segments'])-1,-1,-1):
                片段=轮次['segments'][序号]
                if 片段['kind']=='tool' and 片段['callId']==callId:
                    下标=序号
                    break
            if 下标<0:
                return
            旧=轮次['segments'][下标]
            新=dict(旧)
            新['status']='error' if 是错误 else 'done'
            片段=[]
            for 块 in 内容:
                if 块.get('type')=='text':
                    片段.append(块['text'])
            新['result']=活动预览工具.预览('\n'.join(片段))
            轮次['segments'][下标]=新
        自身.发出(轮次,'tool')

    def 打开(自身,会话标识:str,轮次号:object)->dict|None:
        '托管会话的这一轮，第一次见到时打开并宣布'
        记录=自身.托管(会话标识)
        if 记录 is None:
            return None
        with 自身.锁:
            已知=自身.轮次表.get(会话标识)
            if 已知 is not None and 已知['turn']==轮次号:
                return 已知
            #上一轮没等到 turn/end（重启或拆除）就先当它已完成
            if 已知 is not None:
                自身.结束(已知,'done')
            此刻=当前毫秒()
            新轮次={
                'session':记录,
                'turn':轮次号,
                'status':'running',
                'segments':[],
                'trigger':自身.触发器(会话标识),
                'error':None,
                'startedAt':此刻,
                'updatedAt':此刻,
            }
            自身.轮次表[会话标识]=新轮次
        自身.发出(新轮次,'start')
        return 新轮次

    def 结算(自身,会话标识:str,轮次号:object,原因:dict):
        '按日志记下的原因落定这一轮'
        with 自身.锁:
            轮次=自身.轮次表.get(会话标识)
            if 轮次 is None or 轮次['turn']!=轮次号:
                return
            if 原因['kind']=='error' and 轮次['error'] is None:
                轮次['error']=原因['error']['message']
            if 原因['kind']=='aborted':
                状态='cancelled'
            elif 原因['kind']=='error':
                状态='error'
            else:
                状态='done'
            自身.结束(轮次,状态)

    def 结束(自身,轮次:dict,状态:str):
        '标记结束并只发一次收尾'
        with 自身.锁:
            if 轮次['status']!='running':
                return
            轮次['status']=状态
        自身.发出(轮次,'end')

    def 发出(自身,轮次:dict,变化:str):
        '发一份活动快照'
        with 自身.锁:
            轮次['updatedAt']=当前毫秒()
            值=活动快照工具.快照(轮次)
        自身.上下文.广播('im/activity',值,变化)


class 活动快照工具:
    '一轮活动的不可变视图'
    @staticmethod
    def 快照(轮次:dict)->dict:
        '一轮的不可变视图：片段是拷贝，已发出的片段再也不改'
        值={
            'session':轮次['session'],
            'turn':轮次['turn'],
            'status':轮次['status'],
            'segments':[dict(片段) for 片段 in 轮次['segments']],
            'startedAt':轮次['startedAt'],
            'updatedAt':轮次['updatedAt'],
        }
        if 轮次['trigger'] is not None:
            值['trigger']=轮次['trigger']
        if 轮次['error'] is not None:
            值['error']=轮次['error']
        return 值


class 活动预览工具:
    '一次工具参数或结果的有界预览'
    @staticmethod
    def 预览(值:object)->str:
        '一次工具参数或结果的有界预览'
        文本=值 if isinstance(值,str) else str(值)
        if len(文本)<=活动预览字符数:
            return 文本
        return 文本[:活动预览字符数]+'…'
