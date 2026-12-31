'用户编辑直接调用宿主存储。不再走已删除的 connection 通道'
from __future__ import annotations
lazy from typing import TYPE_CHECKING as 仅类型检查
lazy from ....模型后端.llm import 消息工具
lazy from ..记录.记录 import 记录工具
lazy from ..异常 import 时间线错误
if 仅类型检查:
    from ....依赖.cordis import 上下文
    from ..存储.存储 import 时间线存储
    from ..记录.校验批注 import 时间线批注

__all__=['任务请求器']


class 任务请求器:
    '导入、移除、暂停、优先级和讨论。保存和发到对话是两件事'
    def __init__(自身,上下文:上下文,存储:时间线存储):
        '记下宿主存储。卸下后不再发新的对话消息'
        自身.上下文=上下文
        自身.存储=存储
        自身.已关闭=False

    def 关闭(自身):
        '进行中的编辑是同步的，关掉之后只拒绝新的通知'
        自身.已关闭=True

    @staticmethod
    def 控制正文(结果:dict)->str:
        '对话里带上目标和回复引用，方便模型调用 timeline_reply'
        批注=结果['annotation']
        return '\n\n'.join([
            '时间线'+' · '+'工作控制',
            任务请求器.上下文行(批注,结果.get('context')),
            批注.文本+'\n'+'记录任务状态的变化，再使用回复引用通过 timeline_reply 说明结果或阻碍。',
        ])

    @staticmethod
    def 讨论正文(结果:dict)->str:
        '讨论正文和回复引用一起送进对话'
        批注=结果['annotation']
        return '\n\n'.join([
            '时间线'+' · '+'讨论',
            任务请求器.上下文行(批注,结果.get('context')),
            '请在安全节点处理用户留言，使用回复引用通过 timeline_reply 保存结果，然后继续当前工作。',
            '用户留言'+':\n'+批注.文本,
        ])

    @staticmethod
    def 上下文行(批注:时间线批注,上下文:object)->str:
        '把保存时带回的上下文写成几行，标识保持原样'
        if not isinstance(上下文,dict):
            上下文={}
        目标=批注.目标
        行=[]
        if 目标.种类=='report':
            if 'start' in 上下文 and 'end' in 上下文:
                期间=上下文['start']+' – '+上下文['end']+' ('+目标.报告+')'
            else:
                期间=目标.报告
            行.append('报告'+': '+期间)
            摘要=上下文.get('summary')
            if isinstance(摘要,dict):
                行.append('进度'+': '+' '.join(摘要.get('progress') or []))
        else:
            if 目标.种类=='task':
                标题=上下文.get('taskTitle')
                if 标题:
                    任务行=标题+' ('+目标.任务+')'
                else:
                    任务行=目标.任务
                if 上下文.get('status'):
                    任务行+=' · '+{
                        'pending':'待开始',
                        'active':'进行中',
                        'paused':'已暂停',
                        'blocked':'已阻塞',
                        'done':'已完成',
                        'retired':'已移出计划',
                    }.get(上下文['status'],上下文['status'])
                行.append('任务'+': '+任务行)
            树标题=上下文.get('treeTitle')
            if 树标题:
                计划=树标题+' ('+目标.树+')'
            else:
                计划=目标.树
            行.append('计划'+': '+计划)
            说明=上下文.get('note') or 上下文.get('description') or ''
            if 说明:
                if len(说明)>200:
                    说明=说明[:200]+'…'
                标签='最近进展' if 上下文.get('note') else '详情'
                行.append(标签+': '+说明)
        行.append('回复引用'+': '+批注.标识)
        return '\n'.join(行)

    def 导入树(自身,会话标识:str,请求:dict)->dict:
        '把检查点交给存储。续作消息由存储自己发'
        载荷=dict(请求)
        载荷['action']='import'
        载荷['sessionId']=会话标识
        结果=自身.存储.编辑(载荷)
        if 结果['action']!='import':
            raise 时间线错误('时间线导入响应不合法')
        return 结果

    def 移除树(自身,会话标识:str,树标识:str,草稿:bool=False)->dict:
        '草稿移除只在会话还没开始时允许'
        载荷={
            'action':'remove',
            'sessionId':会话标识,
            'tree':树标识,
        }
        if 草稿:
            载荷['draft']=True
        结果=自身.存储.编辑(载荷)
        if 结果['action']!='remove':
            raise 时间线错误('时间线移除响应不合法')
        return 结果

    def 发送控制(自身,会话标识:str,请求:dict):
        '先保存暂停或继续，需要派发时再写进对话'
        if 请求['action']=='resume':
            正文='继续所选范围内的任务，保留进度。先检查阻塞依赖，再将可执行叶任务设为进行中。'
        else:
            正文='请在安全节点暂停此范围内进行中或待开始的任务，并记录原因。保留已保存的进度和现有阻塞状态。如果还有用户要求的其他工作，请继续处理，否则结束本轮。'
        if 'task' in 请求 and 请求['task'] is not None:
            目标={'kind':'task','tree':请求['tree']['id'],'task':请求['task']['id']}
        else:
            目标={'kind':'tree','tree':请求['tree']['id']}
        结果=自身.存储.编辑({
            'action':'control',
            'sessionId':会话标识,
            'id':记录工具.新建标识('note'),
            'intent':请求['action'],
            'text':正文,
            'target':目标,
        })
        if 结果['action']!='control':
            raise 时间线错误('时间线控制响应不合法')
        if not 结果['dispatch'] or 自身.已关闭:
            return
        送达='accepted'
        try:
            自身.提示(会话标识,任务请求器.控制正文(结果))
        except Exception:
            送达='unknown'
        自身.存储.编辑({
            'action':'delivery',
            'sessionId':会话标识,
            'id':结果['annotation']['id'],
            'delivery':送达,
        })

    def 设置优先级(自身,会话标识:str,请求:dict):
        '只改优先级，不另发一条对话'
        载荷=dict(请求)
        载荷['action']='priority'
        载荷['sessionId']=会话标识
        结果=自身.存储.编辑(载荷)
        if 结果['action']!='priority':
            raise 时间线错误('时间线优先级响应不合法')

    def 讨论(自身,会话标识:str,请求:dict)->dict:
        '保存讨论。已经有回复的不再发消息'
        载荷=dict(请求)
        载荷['action']='annotate'
        载荷['sessionId']=会话标识
        结果=自身.存储.编辑(载荷)
        if 结果['action']!='annotate':
            raise 时间线错误('时间线讨论响应不合法')
        if 结果['annotation']['reply'] is not None or 自身.已关闭:
            return {'notified':True}
        try:
            自身.提示(会话标识,任务请求器.讨论正文(结果))
            return {'notified':True}
        except Exception:
            return {'notified':False}

    def 提示(自身,会话标识:str,文本:str):
        '运行中转向当前步，空闲则排到下一轮'
        智能体=自身.智能体(会话标识)
        if 智能体 is None:
            raise 时间线错误('此对话不可用，请重新打开后再发送任务请求')
        消息=消息工具.创建用户消息({
            'source':{'kind':'user'},
            'content':[{'type':'text','text':文本}],
        })
        if 智能体.状态=='running':
            智能体.转向(消息)
        else:
            智能体.后续(消息)

    def 智能体(自身,会话标识:str)->object|None:
        '先用活着的。没有就让会话控制器恢复'
        智能体=自身.上下文.agents.获取(会话标识)
        if 智能体 is not None:
            return 智能体
        控制器=自身.上下文.获取服务('sessionController',False)
        if 控制器 is None:
            return None
        恢复=控制器.解析智能体(会话标识)
        if isinstance(恢复,dict) and 'error' in 恢复:
            raise 恢复['error']
        if isinstance(恢复,dict) and 'agent' in 恢复:
            return 恢复['agent']
        return 恢复
