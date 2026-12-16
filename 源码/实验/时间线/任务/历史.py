'任务图的一次原子修改、历史和加权进度。输入列表不会被改写'
from ..记录.记录 import 同样
from .进度 import 度量全部

__all__=['记录任务历史']


def 记录任务历史(先前,任务表,时刻):
    '同一次耐久写入里记下语义变化，包括组上推出来的进度'
    之前表={任务['id']:任务 for 任务 in 先前}
    旧度量=度量全部(先前)
    新度量=度量全部(任务表)
    结果=[]
    for 任务 in 任务表:
        旧=之前表.get(任务['id'])
        当前=_快照(任务,新度量.get(任务['id']))
        先前快照=None if 旧 is None else _快照(旧,旧度量.get(旧['id']))
        历史=list(任务['history'] if 旧 is None else 旧['history'])
        详情变了=任务['details']!=( '' if 旧 is None else 旧['details'])
        if (not 详情变了) and 同样(当前,先前快照):
            下一历史=历史
        else:
            条目=dict(当前)
            #完整详情留在任务上。修订只带变更后的前 400 字
            条目['details']=任务['details'][:400] if 详情变了 else ''
            条目['at']=时刻
            条目['previousProgress']=None if 先前快照 is None else 先前快照['progress']
            下一历史=历史+[条目]
        下一=dict(任务)
        下一['history']=下一历史
        结果.append(下一)
    return 结果


def _快照(任务,度量):
    '拿来和上一次比较的字段。详情不进这份快照'
    if 任务['status']=='retired':
        状态='retired'
    elif 度量 is None:
        状态=任务['status']
    else:
        状态=度量['status']
    if 度量 is None:
        进度=任务['done'][0]/任务['done'][1]
    else:
        进度=度量['progress']
    return {
        'parent':任务['parent'],
        'title':任务['title'],
        'description':任务['description'],
        'status':状态,
        'progress':进度,
        'done':list(任务['done']),
        'weight':任务['timeShare'],
        'note':任务['note'],
        'details':'',
        'priority':任务['priority'],
    }
