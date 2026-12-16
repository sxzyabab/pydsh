'计划、阅读和回复讨论。用户自己的编辑不从这些工具进去'
from ..异常 import 时间线错误
from ..任务.进度 import 度量全部
from ..任务.优先级 import 有效优先级


def _参数文本(值,下限,上限,字段):
    '工具参数去空白后的长度。失败时带上字段名'
    if not isinstance(值,str):
        raise 时间线错误(字段+'：必须是字符串')
    文本=值.strip()
    if len(文本)<下限 or len(文本)>上限:
        raise 时间线错误(字段+'：长度不在范围内')
    return 文本


def _可读树(树):
    '给模型的树用组进度替换叶子占位'
    #先量全部进度和沿子树继承的优先级
    度量=度量全部(树['tasks'])
    优先级=有效优先级(树['tasks'])
    根=度量.get(None)
    #组用度量状态；叶子在没有度量时退回自己的完成比
    任务表=[]
    for 任务 in 树['tasks']:
        是组=any(
            子['parent']==任务['id'] and 子['status']!='retired' for 子 in 树['tasks']
        )
        一项=度量.get(任务['id'])
        行={
            'id':任务['id'],
            'parent':任务['parent'],
            'title':任务['title'],
            'description':任务['description'],
            'note':任务['note'],
            'details':任务['details'],
            'weight':任务['timeShare'],
            'priority':任务['priority'],
            'effectivePriority':优先级.get(任务['id']),
            'kind':'group' if 是组 else 'leaf',
            'status':任务['status'] if 一项 is None else 一项['status'],
            'progress':(
                (1 if 任务['status']=='done' else 任务['done'][0]/任务['done'][1])
                if 一项 is None else 一项['progress']
            ),
        }
        if not 是组:
            行['done']=任务['done']
        任务表.append(行)
    #根进度和任务行一起交给模型
    return {
        'id':树['id'],
        'title':树['title'],
        'description':树['description'],
        'progress':None if 根 is None else {'progress':根['progress'],'status':根['status']},
        'tasks':任务表,
    }
