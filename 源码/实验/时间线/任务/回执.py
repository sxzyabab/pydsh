'一次任务批次的进度卡片。不读对话历史，也不读模型输出'
from .进度 import 度量全部

__all__=['任务回执']


def 任务回执(树,任务表,补丁表,时刻):
    '没有语义变化就没有卡片'
    之前={任务['id']:任务 for 任务 in 树['tasks']}
    改过={补丁['id'] for 补丁 in 补丁表}
    变化=[]
    for 任务 in 任务表:
        旧=之前.get(任务['id'])
        退休了=任务['status']=='retired' and (旧 is None or 旧['status']!='retired')
        if 任务['id'] not in 改过 and not 退休了:
            continue
        #列出的字段有一个不同才算变化
        if 旧 is not None and not any(
            任务[字段]!=旧[字段] for 字段 in (
                'parent','title','description','status','done','timeShare',
                'remaining','mode','note','details',
            )
        ):
            continue
        变化.append(任务)
    if len(变化)==0:
        return None
    旧度量=度量全部(树['tasks'])
    新度量=度量全部(任务表)
    父=变化[0]['parent']
    同一父=父 is not None and all(任务['parent']==父 for 任务 in 变化)
    分支=None
    if 同一父:
        for 任务 in 任务表:
            if 任务['id']==父:
                分支=任务['title']
                break
    行表=[]
    for 任务 in 变化[:6]:
        度量=新度量.get(任务['id'])
        if 任务['status']=='retired':
            状态='retired'
        elif 度量 is None:
            状态=任务['status']
        else:
            状态=度量['status']
        旧项=旧度量.get(任务['id'])
        之后=新度量.get(任务['id'])
        行表.append({
            'id':任务['id'],
            'title':任务['title'],
            'note':任务['note'] if 任务['note']!='' else 任务['description'],
            'status':状态,
            'before':0 if 旧项 is None else 旧项['progress'],
            'after':(
                任务['done'][0]/任务['done'][1] if 之后 is None else 之后['progress']
            ),
        })
    旧根=旧度量.get(None)
    新根=新度量.get(None)
    上次=树['lastTaskUpdate'] if 'lastTaskUpdate' in 树 else None
    return {
        'version':1,
        'tree':树['id'],
        'title':树['title'],
        'branch':分支,
        'at':时刻,
        'previousAt':上次,
        'before':0 if 旧根 is None else 旧根['progress'],
        'after':0 if 新根 is None else 新根['progress'],
        'total':len(变化),
        'tasks':行表,
    }
