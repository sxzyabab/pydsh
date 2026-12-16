'会话日志里的时间线记录。这些字典跨过会话投影，按线路读写，不改成对象'
from ..异常 import 记录无效
from .记录 import (
    _对象,_去空白,_必须文本,_非负整数,_非负数,_版本)
from .校验任务 import (
    校验树,校验树标识,校验任务标识,校验笔记标识,校验优先级,校验报告标识,
    校验回执)
from .校验批注 import 校验批注
from .校验报告 import 校验报告

__all__=[
    '校验导入续作',
    '校验树记录','校验导入记录','校验导入就绪','校验移除记录',
    '校验选择记录','校验批注记录','校验回复记录','校验送达记录',
    '校验优先级记录','校验报告记录','校验失败记录','校验请求记录',
]


def 校验导入续作(值):
    '经用户收件箱送出的导入续作'
    数据=_对象(值,['id','text'])
    校验笔记标识(数据['id'])
    if not isinstance(数据['text'],str) or len(数据['text'])<1:
        raise 记录无效('续作正文不能为空')
    return {'id':数据['id'],'text':数据['text']}


def 校验树记录(值):
    '一次已保存的任务树更新'
    数据=_对象(值,['version','sessionId','callId','tree'],可选=('receipt',))
    _版本(数据)
    结果={
        'version':1,
        'sessionId':_必须文本(数据['sessionId']),
        'callId':_必须文本(数据['callId']),
        'tree':校验树(数据['tree']),
    }
    if 'receipt' in 数据 and 数据['receipt'] is not None:
        结果['receipt']=校验回执(数据['receipt'])
    elif 'receipt' in 数据:
        结果['receipt']=None
    return 结果


def 校验导入记录(值):
    '导入的树和它的讨论'
    基础=校验树记录(值)
    if not isinstance(值,dict):
        raise 记录无效('导入记录必须是对象')
    批注表=[]
    if not isinstance(值.get('annotations'),list):
        raise 记录无效('导入讨论必须是列表')
    for 项 in 值['annotations']:
        批注表.append(校验批注(项))
    基础['annotations']=批注表
    if 'prepared' in 值 and 值['prepared'] is not None:
        if 值['prepared'] is not True:
            raise 记录无效('prepared 只能是 true')
        基础['prepared']=True
    if 'continuation' in 值 and 值['continuation'] is not None:
        基础['continuation']=校验导入续作(值['continuation'])
    return 基础


def 校验导入就绪(值):
    '整份导入已经写入耐久存储后的标记'
    数据=_对象(值,['version','sessionId','callId'])
    _版本(数据)
    return {
        'version':1,
        'sessionId':_必须文本(数据['sessionId']),
        'callId':_必须文本(数据['callId']),
    }


def 校验移除记录(值):
    '从当前计划拿掉一棵树'
    数据=_对象(值,['version','sessionId','treeId'])
    _版本(数据)
    return {
        'version':1,
        'sessionId':_必须文本(数据['sessionId']),
        'treeId':校验树标识(数据['treeId']),
    }


def 校验选择记录(值):
    '选中一棵已保存的树'
    数据=_对象(值,['version','sessionId','callId','treeId'])
    _版本(数据)
    return {
        'version':1,
        'sessionId':_必须文本(数据['sessionId']),
        'callId':_必须文本(数据['callId']),
        'treeId':校验树标识(数据['treeId']),
    }


def 校验批注记录(值):
    '用户写下的讨论或控制请求'
    数据=_对象(值,['version','sessionId','annotation'])
    _版本(数据)
    return {
        'version':1,
        'sessionId':_必须文本(数据['sessionId']),
        'annotation':校验批注(数据['annotation']),
    }


def 校验回复记录(值):
    '模型对一条讨论的回复'
    数据=_对象(值,['version','sessionId','id','text','createdAt'])
    _版本(数据)
    return {
        'version':1,
        'sessionId':_必须文本(数据['sessionId']),
        'id':校验笔记标识(数据['id']),
        'text':_去空白(数据['text'],1,4000),
        'createdAt':_非负数(数据['createdAt']),
    }


def 校验送达记录(值):
    '控制请求有没有被收下。sending 不能写进这条记录'
    数据=_对象(值,['version','sessionId','id','delivery'])
    _版本(数据)
    送达=数据['delivery']
    if 送达!='accepted' and 送达!='unknown':
        raise 记录无效('送达只能是 accepted 或 unknown')
    return {
        'version':1,
        'sessionId':_必须文本(数据['sessionId']),
        'id':校验笔记标识(数据['id']),
        'delivery':送达,
    }


def 校验优先级记录(值):
    '用户改过的优先级'
    数据=_对象(值,[
        'version','sessionId','treeId','taskId','priority','createdAt',
    ])
    _版本(数据)
    return {
        'version':1,
        'sessionId':_必须文本(数据['sessionId']),
        'treeId':校验树标识(数据['treeId']),
        'taskId':校验任务标识(数据['taskId']),
        'priority':校验优先级(数据['priority']),
        'createdAt':_非负数(数据['createdAt']),
    }


def 校验报告记录(值):
    '一份已校验的区间报告'
    数据=_对象(值,['version','sessionId','report'])
    _版本(数据)
    return {
        'version':1,
        'sessionId':_必须文本(数据['sessionId']),
        'report':校验报告(数据['report']),
    }


def 校验失败记录(值):
    '一次失败的区间报告'
    数据=_对象(值,['version','sessionId','id','message'])
    _版本(数据)
    return {
        'version':1,
        'sessionId':_必须文本(数据['sessionId']),
        'id':校验报告标识(数据['id']),
        'message':_必须文本(数据['message']),
    }


def 校验请求记录(值):
    '报告请求，以及它复用的会话前缀长度'
    数据=_对象(值,[
        'version','sessionId','id','contextSeq','prefixLength','request',
    ])
    _版本(数据)
    if not isinstance(数据['request'],(dict,list,str,int,float,bool)) and 数据['request'] is not None:
        raise 记录无效('请求体必须是 JSON')
    return {
        'version':1,
        'sessionId':_必须文本(数据['sessionId']),
        'id':校验报告标识(数据['id']),
        'contextSeq':_非负整数(数据['contextSeq']),
        'prefixLength':_非负整数(数据['prefixLength']),
        'request':数据['request'],
    }
