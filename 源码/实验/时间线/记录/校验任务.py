'会话日志里的时间线记录。这些字典跨过会话投影，按线路读写，不改成对象'
import uuid
from ..异常 import 记录无效
from .记录 import (
    状态表,优先级表,笔记旧式,时间上限,
    _对象,_标识,_是数,_文本,_文本长度,_去空白,_可空文本,
    _数,_非负数,_正数,_非负或空,_比例,_可空比例,_正整数,
)

__all__=[
    '校验任务标识','校验树标识','校验报告标识','校验笔记标识',
    '校验优先级','校验时间戳','校验任务','校验修订',
    '校验补丁','校验树','校验回执',
]


def 校验任务标识(值):
    '树内由模型指定的标识，去空白后 1 到 80 字'
    return _标识(值)


def 校验树标识(值):
    '宿主分配的树标识'
    return _标识(值)


def 校验报告标识(值):
    '报告标识'
    return _标识(值)


def 校验笔记标识(值):
    '新笔记是 uuid，旧日志里还有 note- 加 16 位十六进制'
    if isinstance(值,str) and 笔记旧式.fullmatch(值) is not None:
        return 值
    if not isinstance(值,str):
        raise 记录无效('笔记标识必须是字符串')
    try:
        uuid.UUID(值)
    except ValueError:
        raise 记录无效('笔记标识必须是 uuid')
    return 值


def 校验优先级(值):
    '用户选的优先级，或明确的空'
    if 值 is None:
        return None
    if 值 not in 优先级表:
        raise 记录无效('优先级不在 P0 到 P3')
    return 值


def 校验时间戳(值):
    '墙钟毫秒。拒绝布尔和非有限数'
    if not _是数(值) or 值<0 or 值>时间上限:
        raise 记录无效('时间戳超出范围')
    return 值


def 校验任务(值):
    '一棵树里的一条任务，含编辑历史'
    状态=_校验任务状态(值)
    历史=[]
    if 'history' in 值:
        if not isinstance(值['history'],list):
            raise 记录无效('任务历史必须是列表')
        for 项 in 值['history']:
            历史.append(校验修订(项))
    状态['history']=历史
    return 状态


def 校验修订(值):
    '历史里的一次编辑。进度是 0 到 1'
    数据=_对象(值,[
        'parent','title','description','status','done','note','details',
        'priority','at','progress','previousProgress','weight',
    ])
    return {
        'parent':_父标识(数据['parent']),
        'title':_去空白(数据['title'],1,120),
        'description':_文本(数据['description'],320),
        'status':_状态(数据['status']),
        'done':_完成(数据['done']),
        'note':_文本(数据['note'],400),
        'details':_文本(数据['details'],4000),
        'priority':校验优先级(数据['priority']),
        'at':校验时间戳(数据['at']),
        'progress':_比例(数据['progress']),
        'previousProgress':_可空比例(数据['previousProgress']),
        'weight':_正数(数据['weight']),
    }


def 校验补丁(值):
    '一次任务更新。id 必填，其余字段可缺'
    #必须是对象，不能带允许表以外的键，id 不能缺
    if not isinstance(值,dict):
        raise 记录无效('任务补丁必须是对象')
    允许={
        'id','parent','title','description','status','done','timeShare',
        'remaining','mode','note','details','subtree',
    }
    for 键 in 值:
        if 键 not in 允许:
            raise 记录无效('任务补丁有未知字段')
    if 'id' not in 值:
        raise 记录无效('任务补丁缺少 id')
    结果={'id':校验任务标识(值['id'])}
    #出现的字段才校验并收下，没写的留给合并时沿用
    if 'parent' in 值:
        结果['parent']=_父标识(值['parent'])
    if 'title' in 值:
        结果['title']=_去空白(值['title'],1,120)
    if 'description' in 值:
        结果['description']=_文本(值['description'],320)
    if 'status' in 值:
        结果['status']=_状态(值['status'])
    if 'done' in 值:
        结果['done']=_完成(值['done'])
    if 'timeShare' in 值:
        结果['timeShare']=_正数(值['timeShare'])
    if 'remaining' in 值:
        结果['remaining']=_非负或空(值['remaining'])
    if 'mode' in 值:
        结果['mode']=_模式(值['mode'])
    if 'note' in 值:
        结果['note']=_文本(值['note'],400)
    if 'details' in 值:
        结果['details']=_文本(值['details'],4000)
    #subtree 写了就必须是布尔
    if 'subtree' in 值:
        if 值['subtree'] is not True and 值['subtree'] is not False:
            raise 记录无效('subtree 必须是布尔')
        结果['subtree']=值['subtree']
    return 结果


def 校验树(值):
    '一棵任务树和它的任务表'
    数据=_对象(值,['id','title','description','tasks','createdAt'],可选=(
        'lastTaskUpdate',))
    任务表=[]
    if not isinstance(数据['tasks'],list):
        raise 记录无效('任务表必须是列表')
    for 项 in 数据['tasks']:
        任务表.append(校验任务(项))
    结果={
        'id':校验树标识(数据['id']),
        'title':_去空白(数据['title'],1,120),
        'description':_文本(数据['description'],320),
        'tasks':任务表,
        'createdAt':_数(数据['createdAt']),
    }
    if 'lastTaskUpdate' in 数据:
        结果['lastTaskUpdate']=校验时间戳(数据['lastTaskUpdate'])
    return 结果


def 校验回执(值):
    '一次任务更新后给对话卡片的变化。普通工具文本不含它'
    #版本固定为 1；列出的任务在 1 到 6 条
    数据=_对象(值,[
        'version','tree','title','branch','at','previousAt','before',
        'after','total','tasks',
    ])
    if 数据['version']!=1:
        raise 记录无效('回执版本必须是 1')
    任务表=[]
    if not isinstance(数据['tasks'],list):
        raise 记录无效('回执任务必须是列表')
    if len(数据['tasks'])<1 or len(数据['tasks'])>6:
        raise 记录无效('回执任务数量超出 1 到 6')
    #每一行的标识、标题、说明、状态和前后进度各自校验
    for 项 in 数据['tasks']:
        行=_对象(项,['id','title','note','status','before','after'])
        任务表.append({
            'id':校验任务标识(行['id']),
            'title':_文本长度(行['title'],1,120),
            'note':_文本(行['note'],400),
            'status':_状态(行['status']),
            'before':_比例(行['before']),
            'after':_比例(行['after']),
        })
    #总数不能小于列出的行；上次时刻可以空
    总数=_正整数(数据['total'],1000)
    if 总数<len(任务表):
        raise 记录无效('回执总数不能小于列出的任务')
    上次=数据['previousAt']
    if 上次 is not None:
        上次=校验时间戳(上次)
    return {
        'version':1,
        'tree':校验树标识(数据['tree']),
        'title':_文本长度(数据['title'],1,120),
        'branch':_可空文本(数据['branch'],120),
        'at':校验时间戳(数据['at']),
        'previousAt':上次,
        'before':_比例(数据['before']),
        'after':_比例(数据['after']),
        'total':总数,
        'tasks':任务表,
    }


def _校验任务状态(值):
    '任务当前字段。历史由校验任务另收'
    数据=_对象(值,[
        'id','parent','title','description','status','done','timeShare',
        'remaining','mode','note','details','createdAt','updatedAt',
    ],可选=('priority','history'))
    优先级=None
    if 'priority' in 数据:
        优先级=校验优先级(数据['priority'])
    return {
        'id':校验任务标识(数据['id']),
        'parent':_父标识(数据['parent']),
        'title':_去空白(数据['title'],1,120),
        'description':_文本(数据['description'],320),
        'status':_状态(数据['status']),
        'done':_完成(数据['done']),
        'timeShare':_正数(数据['timeShare']),
        'remaining':_非负或空(数据['remaining']),
        'mode':_模式(数据['mode']),
        'note':_文本(数据['note'],400),
        'details':_文本(数据['details'],4000),
        'priority':优先级,
        'createdAt':_数(数据['createdAt']),
        'updatedAt':_数(数据['updatedAt']),
    }


def _父标识(值):
    '根任务的父级是空'
    if 值 is None:
        return None
    return 校验任务标识(值)


def _状态(值):
    '任务状态闭集'
    if 值 not in 状态表:
        raise 记录无效('任务状态不合法')
    return 值


def _模式(值):
    '组内是串行还是并行'
    if 值!='serial' and 值!='parallel':
        raise 记录无效('任务模式不合法')
    return 值


def _完成(值):
    '完成单位和总单位。总单位必须大于 0'
    if not isinstance(值,(list,tuple)) or len(值)!=2:
        raise 记录无效('完成度必须是两个数')
    已完成=_非负数(值[0])
    总数=_正数(值[1])
    return [已完成,总数]
