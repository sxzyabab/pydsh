'用户编辑在进会话状态之前先校验。键名保持上游英文'
from .校验任务 import (
    校验笔记标识,校验树标识,校验任务标识,校验报告标识,校验优先级)
from .记录 import 检查点字节,_去空白
from ..异常 import 记录无效
from ..策略.策略 import 输出语言表

__all__=['校验编辑请求','校验浏览器语言']


def 校验浏览器语言(值):
    '只接受时间线能输出的语言标识'
    if 值 not in 输出语言表:
        raise 记录无效('界面语言不在时间线输出语言里')
    return 值


def 校验编辑请求(值):
    '用户动作。导入和移除会进维护，其余直接写记录'
    if not isinstance(值,dict) or 'action' not in 值:
        raise 记录无效('编辑请求缺少 action')
    动作=值['action']
    if 动作=='import':
        return _导入(值)
    if 动作=='remove':
        return _移除(值)
    if 动作=='control':
        return _控制(值)
    if 动作=='delivery':
        return _送达(值)
    if 动作=='annotate':
        return _讨论(值)
    if 动作=='priority':
        return _优先级(值)
    raise 记录无效('未知的编辑动作')


def _会话(值):
    '会话标识 1 到 256 字'
    标识=值.get('sessionId')
    if not isinstance(标识,str) or len(标识)<1 or len(标识)>256:
        raise 记录无效('会话标识长度不合法')
    return 标识


def _导入(值):
    '导入检查点。copy 和 continue 缺省为否'
    _只许(值,('action','sessionId','id','content','copy','continue'))
    内容=值.get('content')
    if not isinstance(内容,str) or len(内容.encode('utf-8'))>检查点字节:
        raise 记录无效('导入内容超出大小')
    标识=值.get('id')
    if not isinstance(标识,str) or len(标识)<1 or len(标识)>128:
        raise 记录无效('导入标识长度不合法')
    复制=值['copy'] if 'copy' in 值 else False
    继续=值['continue'] if 'continue' in 值 else False
    if 复制 is not True and 复制 is not False:
        raise 记录无效('copy 必须是布尔')
    if 继续 is not True and 继续 is not False:
        raise 记录无效('continue 必须是布尔')
    return {
        'action':'import',
        'sessionId':_会话(值),
        'id':标识,
        'content':内容,
        'copy':复制,
        'continue':继续,
    }


def _移除(值):
    '移除一棵树。draft 可选'
    _只许(值,('action','sessionId','tree','draft'))
    结果={
        'action':'remove',
        'sessionId':_会话(值),
        'tree':校验树标识(值.get('tree')),
    }
    if 'draft' in 值:
        if 值['draft'] is not True and 值['draft'] is not False:
            raise 记录无效('draft 必须是布尔')
        结果['draft']=值['draft']
    return 结果


def _控制(值):
    '暂停或继续'
    _只许(值,('action','sessionId','target','id','intent','text'))
    意图=值.get('intent')
    if 意图!='pause' and 意图!='resume':
        raise 记录无效('控制意图不合法')
    return {
        'action':'control',
        'sessionId':_会话(值),
        'target':_控制目标(值.get('target')),
        'id':校验笔记标识(值.get('id')),
        'intent':意图,
        'text':_去空白(值.get('text'),1,4000),
    }


def _送达(值):
    '把 sending 收成 accepted 或 unknown'
    _只许(值,('action','sessionId','id','delivery'))
    送达=值.get('delivery')
    if 送达!='accepted' and 送达!='unknown':
        raise 记录无效('送达只能是 accepted 或 unknown')
    return {
        'action':'delivery',
        'sessionId':_会话(值),
        'id':校验笔记标识(值.get('id')),
        'delivery':送达,
    }


def _讨论(值):
    '给树、任务或报告写讨论'
    _只许(值,('action','sessionId','target','id','text'))
    return {
        'action':'annotate',
        'sessionId':_会话(值),
        'target':_讨论目标(值.get('target')),
        'id':校验笔记标识(值.get('id')),
        'text':_去空白(值.get('text'),1,4000),
    }


def _优先级(值):
    '改一条任务的优先级'
    _只许(值,('action','sessionId','tree','task','priority'))
    return {
        'action':'priority',
        'sessionId':_会话(值),
        'tree':校验树标识(值.get('tree')),
        'task':校验任务标识(值.get('task')),
        'priority':校验优先级(值.get('priority')),
    }


def _控制目标(值):
    '控制只能指向树或任务'
    if not isinstance(值,dict) or 'kind' not in 值:
        raise 记录无效('控制目标不合法')
    if 值['kind']=='tree':
        _只许(值,('kind','tree'))
        return {'kind':'tree','tree':校验树标识(值.get('tree'))}
    if 值['kind']=='task':
        _只许(值,('kind','tree','task'))
        return {
            'kind':'task',
            'tree':校验树标识(值.get('tree')),
            'task':校验任务标识(值.get('task')),
        }
    raise 记录无效('控制目标不合法')


def _讨论目标(值):
    '讨论可以再指向一份报告'
    if isinstance(值,dict) and 值.get('kind')=='report':
        _只许(值,('kind','report'))
        return {'kind':'report','report':校验报告标识(值.get('report'))}
    return _控制目标(值)


def _只许(值,键表):
    '请求不能多带字段'
    for 键 in 值:
        if 键 not in 键表:
            raise 记录无效('编辑请求有未知字段')
