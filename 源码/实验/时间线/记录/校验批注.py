'会话日志里的时间线记录。这些字典跨过会话投影，按线路读写，不改成对象'
from ..异常 import 记录无效
from .记录 import _对象,_只许,_去空白,_非负数
from .校验任务 import (
    校验任务标识,校验树标识,校验报告标识,校验笔记标识,校验时间戳)

__all__=['校验批注']


def 校验批注(值):
    '一条讨论。控制请求不能指向报告'
    数据=_对象(值,[
        'id','target','text','createdAt','reply',
    ],可选=('control',))
    目标=_校验目标(数据['target'],True)
    回复=_校验回复(数据['reply'])
    控制=None
    if 'control' in 数据:
        控制=_校验控制(数据['control'])
        if 目标['kind']=='report':
            raise 记录无效('控制请求只能指向任务或任务树')
    结果={
        'id':校验笔记标识(数据['id']),
        'target':目标,
        'text':_去空白(数据['text'],1,4000),
        'createdAt':校验时间戳(数据['createdAt']),
        'reply':回复,
    }
    if 控制 is not None:
        结果['control']=控制
    return 结果


def _校验目标(值,允许报告):
    '讨论可以指向树、任务，或在允许时指向报告'
    if not isinstance(值,dict) or 'kind' not in 值:
        raise 记录无效('目标缺少 kind')
    种类=值['kind']
    if 种类=='tree':
        _只许(值,('kind','tree'))
        return {'kind':'tree','tree':校验树标识(值['tree'])}
    if 种类=='task':
        _只许(值,('kind','tree','task'))
        return {
            'kind':'task',
            'tree':校验树标识(值['tree']),
            'task':校验任务标识(值['task']),
        }
    if 种类=='report' and 允许报告:
        _只许(值,('kind','report'))
        return {'kind':'report','report':校验报告标识(值['report'])}
    raise 记录无效('目标种类不合法')


def _校验回复(值):
    '还没有回复时是空，有回复时带正文和时间'
    if 值 is None:
        return None
    数据=_对象(值,['text','createdAt'])
    return {
        'text':_去空白(数据['text'],1,4000),
        'createdAt':校验时间戳(数据['createdAt']),
    }


def _校验控制(值):
    '暂停或继续，以及它有没有被确认'
    数据=_对象(值,['action','delivery','outcome'])
    动作=数据['action']
    if 动作!='pause' and 动作!='resume':
        raise 记录无效('控制动作只能是 pause 或 resume')
    送达=数据['delivery']
    if 送达 not in ('sending','accepted','unknown'):
        raise 记录无效('送达状态不合法')
    结局=数据['outcome']
    if 结局 is not None:
        结局对象=_对象(结局,['status','at'])
        状态=结局对象['status']
        if 状态 not in ('applied','completed','unavailable','answered','superseded'):
            raise 记录无效('控制结局不合法')
        结局={'status':状态,'at':_非负数(结局对象['at'])}
    return {'action':动作,'delivery':送达,'outcome':结局}
