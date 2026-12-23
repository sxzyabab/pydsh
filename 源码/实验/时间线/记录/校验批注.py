'会话日志里的时间线记录。字典只在投影与日志边界进出，进程内用批注对象'
from __future__ import annotations
from dataclasses import dataclass as 数据类
from ..异常 import 记录无效
from .记录 import 记录工具
from .校验任务 import 任务校验工具

__all__=[
    '树目标','任务目标','报告目标','目标校验工具',
    '时间线回复','时间线控制结局','时间线控制','时间线批注','批注校验工具',
]


@数据类(frozen=True)
class 树目标:
    '讨论或控制指向整棵树'
    树: str
    种类='tree'

    def 到字典(自身)->dict:
        '写回线路目标对象'
        return {'kind':'tree','tree':自身.树}


@数据类(frozen=True)
class 任务目标:
    '讨论或控制指向树里的一条任务'
    树: str
    任务: str
    种类='task'

    def 到字典(自身)->dict:
        '写回线路目标对象'
        return {'kind':'task','tree':自身.树,'task':自身.任务}


@数据类(frozen=True)
class 报告目标:
    '讨论指向一份报告'
    报告: str
    种类='report'

    def 到字典(自身)->dict:
        '写回线路目标对象'
        return {'kind':'report','report':自身.报告}


class 目标校验工具:
    '讨论与控制目标的判别联合解析'
    @staticmethod
    def 从控制字典(值:object)->树目标 |任务目标:
        '控制只能指向树或任务'
        if not isinstance(值,dict) or 'kind' not in 值:
            raise 记录无效('目标缺少 kind')
        种类=值['kind']
        if 种类=='tree':
            记录工具.校验只含键(值,('kind','tree'))
            return 树目标(任务校验工具.校验树标识(值.get('tree')))
        if 种类=='task':
            记录工具.校验只含键(值,('kind','tree','task'))
            return 任务目标(
                任务校验工具.校验树标识(值.get('tree')),
                任务校验工具.校验任务标识(值.get('task')),
            )
        raise 记录无效('目标种类不合法')

    @staticmethod
    def 从讨论字典(值:object)->树目标 |任务目标 |报告目标:
        '讨论可以再指向一份报告'
        if isinstance(值,dict) and 值.get('kind')=='report':
            记录工具.校验只含键(值,('kind','report'))
            return 报告目标(任务校验工具.校验报告标识(值.get('report')))
        return 目标校验工具.从控制字典(值)


class 批注校验工具:
    '批注、回复与控制请求的线路记录入口校验'
    @staticmethod
    def 校验批注(值:object)->dict:
        '一条讨论。控制请求不能指向报告'
        数据=记录工具.校验对象(值,[
            'id','target','text','createdAt','reply',
        ],可选=('control',))
        目标=目标校验工具.从讨论字典(数据['target'])
        回复=批注校验工具.校验回复(数据['reply'])
        控制=None
        if 'control' in 数据:
            控制=批注校验工具.校验控制(数据['control'])
            if isinstance(目标,报告目标):
                raise 记录无效('控制请求只能指向任务或任务树')
        结果={
            'id':任务校验工具.校验笔记标识(数据['id']),
            'target':目标.到字典(),
            'text':记录工具.校验去空白(数据['text'],1,4000),
            'createdAt':任务校验工具.校验时间戳(数据['createdAt']),
            'reply':回复,
        }
        if 控制 is not None:
            结果['control']=控制
        return 结果

    @staticmethod
    def 包装批注表(批注表:list)->list:
        '投影里的批注字典收成进程内对象'
        结果=[]
        for 项 in 批注表:
            结果.append(时间线批注.从原始(项))
        return 结果

    @staticmethod
    def 校验回复(值:object)->dict|None:
        '还没有回复时是空，有回复时带正文和时间'
        if 值 is None:
            return None
        数据=记录工具.校验对象(值,['text','createdAt'])
        return {
            'text':记录工具.校验去空白(数据['text'],1,4000),
            'createdAt':任务校验工具.校验时间戳(数据['createdAt']),
        }

    @staticmethod
    def 校验控制(值:object)->dict:
        '暂停或继续，以及它有没有被确认'
        数据=记录工具.校验对象(值,['action','delivery','outcome'])
        动作=数据['action']
        if 动作!='pause' and 动作!='resume':
            raise 记录无效('控制动作只能是 pause 或 resume')
        送达=数据['delivery']
        if 送达 not in ('sending','accepted','unknown'):
            raise 记录无效('送达状态不合法')
        结局=数据['outcome']
        if 结局 is not None:
            结局对象=记录工具.校验对象(结局,['status','at'])
            状态=结局对象['status']
            if 状态 not in ('applied','completed','unavailable','answered','superseded'):
                raise 记录无效('控制结局不合法')
            结局={'status':状态,'at':记录工具.校验非负数(结局对象['at'])}
        return {'action':动作,'delivery':送达,'outcome':结局}


@数据类(frozen=True)
class 时间线回复:
    '一条讨论上已经写下的回复'
    文本: str
    创建时刻: object

    @staticmethod
    def 从原始(值:dict)->时间线回复:
        '校验过的回复字典收成对象'
        return 时间线回复(值['text'],值['createdAt'])

    def 转字典(自身)->dict:
        '写回线路回复对象'
        return {'text':自身.文本,'createdAt':自身.创建时刻}


@数据类(frozen=True)
class 时间线控制结局:
    '控制请求已经记下的结局'
    状态: str
    时刻: object

    @staticmethod
    def 从原始(值:dict)->时间线控制结局:
        '校验过的结局字典收成对象'
        return 时间线控制结局(值['status'],值['at'])

    def 转字典(自身)->dict:
        '写回线路结局对象'
        return {'status':自身.状态,'at':自身.时刻}


@数据类(frozen=True)
class 时间线控制:
    '暂停或继续，以及送达和结局'
    动作: str
    送达: str
    结局: object

    @staticmethod
    def 从原始(值:dict)->时间线控制:
        '校验过的控制字典收成对象'
        结局=None if 值['outcome'] is None else 时间线控制结局.从原始(值['outcome'])
        return 时间线控制(值['action'],值['delivery'],结局)

    def 转字典(自身)->dict:
        '写回线路控制对象'
        return {
            'action':自身.动作,
            'delivery':自身.送达,
            'outcome':None if 自身.结局 is None else 自身.结局.转字典(),
        }


@数据类(frozen=True)
class 时间线批注:
    '一条讨论或控制请求。进程内只认这一份'
    标识: str
    目标: object
    文本: str
    创建时刻: object
    回复: object
    控制: object

    @staticmethod
    def 从原始(值:dict)->时间线批注:
        '校验过的批注字典收成对象'
        回复=None if 值['reply'] is None else 时间线回复.从原始(值['reply'])
        控制=None if 'control' not in 值 else 时间线控制.从原始(值['control'])
        return 时间线批注(
            值['id'],
            目标校验工具.从讨论字典(值['target']),
            值['text'],
            值['createdAt'],
            回复,
            控制,
        )

    def 转字典(自身)->dict:
        '写回会话记录里的批注对象'
        结果={
            'id':自身.标识,
            'target':自身.目标.到字典(),
            'text':自身.文本,
            'createdAt':自身.创建时刻,
            'reply':None if 自身.回复 is None else 自身.回复.转字典(),
        }
        if 自身.控制 is not None:
            结果['control']=自身.控制.转字典()
        return 结果
