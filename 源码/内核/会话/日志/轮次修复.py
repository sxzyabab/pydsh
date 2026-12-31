'会话修复：中断与分叉时，为打开轮次补出确定性的关闭事件与未完成工具结果'
from __future__ import annotations
lazy from dataclasses import dataclass as 数据类
lazy from ....模型后端.llm import 标识构造工具
lazy from ....模型后端.llm import 消息工具
lazy from ....工具.值 import 解析数据类,字段
lazy from ..事件.信封 import 会话事件

__all__=['工具未启动','工具结局未知','轮次修复工具','轮次关闭起因','未完成调用']

工具未启动='TOOL_NOT_STARTED'
工具结局未知='TOOL_OUTCOME_UNKNOWN'
中断已启动文案='工具调用在已记录后被中断，但没有耐久记下结果。结局未知。是否重试请按工具语义决定：只读或幂等才可重试；若可能有副作用，先核对外部状态或询问用户。不要盲目重试。'
中断未启动文案='工具调用在 Harness 记为已启动之前被中断。若仍需要则重试。'
分叉已启动文案='本分支继承的历史记录了该工具调用已启动，但不含其结果。父会话可能在分叉点之后完成了它。是否重试请按工具语义决定：只读或幂等才可重试；若可能有副作用，先核对外部状态或询问用户。不要盲目重试。'
分叉未启动文案='本分支继承的历史没有该工具调用已启动的记录。父会话可能在分叉点之后执行了它。是否重试请按工具语义决定：只读或幂等才可重试；若可能有副作用，先核对外部状态或询问用户。不要盲目重试。'

@数据类(frozen=True)
class 未完成调用:
    '打开步骤里还没有结果的一次工具调用。调用序号缺席表示尚未记为已启动'
    步骤:object
    调用序号:object=None

@解析数据类(错误=ValueError)
class 轮次关闭起因:
    '合成关闭事件的起因。种类是线上 kind，两段文案按工具是否已记为启动选用'
    种类:str=字段(键名='kind')
    已启动文案:str=字段()
    未启动文案:str=字段()

    @classmethod
    def 从字典(类,值:object)->轮次关闭起因:
        '把调用方给的 kind 字典解析成起因；未知种类抛错'
        种类=值['kind'] if isinstance(值,dict) and 'kind' in 值 else None
        if 种类=='interrupted':
            return 类(种类,中断已启动文案,中断未启动文案)
        if 种类=='forked':
            return 类(种类,分叉已启动文案,分叉未启动文案)
        raise ValueError(f'轮次关闭起因不认识：{种类!r}')

    def 说明(自身,已启动:bool)->str:
        '按是否已记为启动取对应说明'
        return 自身.已启动文案 if 已启动 else 自身.未启动文案

class 轮次修复工具:
    '中断与分叉时为打开尾轮次补出确定性的关闭事件与未完成工具结果'

    @staticmethod
    def 打开轮次关闭器(事件列表:list,起因:dict)->list:
        '返回关闭打开尾轮次的确定性合成事件。起因 kind 为 interrupted 或 forked'
        起因对象=轮次关闭起因.从字典(起因)
        # 扫日志，记下还开着的轮次、步骤，以及没有结果的工具调用
        打开轮次=None
        打开步骤=None
        未完成={}
        for 事件 in 事件列表:
            match 事件.类型:
                case 'turn/start':
                    打开轮次=事件.数据['turn']
                    打开步骤=None
                    未完成.clear()
                case 'turn/end':
                    打开轮次=None
                    打开步骤=None
                    未完成.clear()
                case 'step/start':
                    打开步骤=事件.数据['step']
                case 'step/end':
                    未完成.clear()
                    打开步骤=None
                case 'assistant/message':
                    步骤=事件.数据['step']
                    for 块 in 事件.数据['message']['content']:
                        if 块['type']=='tool-call':
                            未完成[块['id']]=未完成调用(步骤)
                case 'tool/call':
                    调用号=事件.数据['callId']
                    项=未完成.get(调用号)
                    if 项 is not None:
                        未完成[调用号]=未完成调用(项.步骤,事件.序号)
                case 'tool/result':
                    未完成.pop(事件.数据['message']['source']['callId'],None)
        # 尾上没有打开的轮次，就不合成关闭事件
        if len(事件列表)==0:
            return []
        最后=事件列表[-1]
        if 打开轮次 is None or 最后 is None:
            return []
        序号=最后.序号+1
        时间=最后.时间戳
        关闭列表=[]
        # 每个未完成调用补一条工具结果，再补 step/end 和 turn/end
        for 调用号,项 in 未完成.items():
            步骤=项.步骤
            调用序号=项.调用序号
            已启动=调用序号 is not None
            说明=起因对象.说明(已启动)
            错误={'name':'ToolOutcomeUnknownError','code':工具结局未知} if 已启动 else {'name':'ToolNotStartedError','code':工具未启动}
            消息=消息工具.冻结消息({
                'id':标识构造工具.消息标识(f'{起因对象.种类}-tool-result-{调用号}-{序号}'),
                'role':'tool',
                'toolCallId':标识构造工具.调用标识(调用号),
                'isError':True,
                'source':{'kind':'tool','callId':标识构造工具.调用标识(调用号)},
                'content':[{'type':'text','text':说明}],
            })
            记录={
                'type':'tool/result',
                'seq':序号,
                'time':时间,
                'data':{
                    'turn':打开轮次,
                    'step':步骤,
                    'message':消息,
                    'error':错误,
                },
                'surfaceOp':'append',
            }
            if 已启动:
                记录['sourceEventSeqs']=[调用序号]
            关闭列表.append(会话事件.从原始(记录))
            序号+=1
        if 打开步骤 is not None:
            关闭列表.append(会话事件.从原始({
                'type':'step/end',
                'seq':序号,
                'time':时间,
                'data':{'turn':打开轮次,'step':打开步骤},
            }))
            序号+=1
        关闭列表.append(会话事件.从原始({
            'type':'turn/end',
            'seq':序号,
            'time':时间,
            'data':{'turn':打开轮次,'reason':{'kind':起因对象.种类}},
        }))
        return 关闭列表

    @staticmethod
    def 中断轮次关闭器(事件列表:list)->list:
        '崩溃恢复入口：关闭被中断的打开尾轮次'
        return 轮次修复工具.打开轮次关闭器(事件列表,{'kind':'interrupted'})

    @staticmethod
    def 构建分叉种子(事件列表:list,边界:int)->list:
        """复制含端点前缀，标记继承切断，用分叉结局关闭打开尾。
        调用方保证边界是已有连续序号"""
        前缀=list(事件列表[:边界+1])
        前缀.append(会话事件.从原始({
            'type':'session/end-seed',
            'seq':边界+1,
            'time':事件列表[边界].时间戳,
            'data':{'inherited':True},
        }))
        return 前缀+轮次修复工具.打开轮次关闭器(前缀,{'kind':'forked'})
