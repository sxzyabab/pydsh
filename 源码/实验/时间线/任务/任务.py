'任务图的一次原子修改、历史和加权进度。输入列表不会被改写'
from ..记录.校验任务 import 校验任务,校验补丁
from ..异常 import 记录无效
from .进度 import 度量全部

__all__=['补任务']


def 补任务(先前,输入,时刻,上限,来源='edit'):
    '整批都合法才返回新任务表。未知父级、环和非法组不会改到输入'
    #数量越界直接失败；补丁先校验，旧任务拷进表里改
    if not isinstance(输入,list) or len(输入)<1 or len(输入)>上限:
        raise 记录无效('任务批次数量超出范围')
    补丁表=[]
    for 项 in 输入:
        补丁表.append(校验补丁(项))
    任务表={}
    for 任务 in 先前:
        任务表[任务['id']]=dict(任务)
    #同一标识出现两次、完成度越过总量、或该写说明却没写，整批失败
    见过=set()
    for 补丁 in 补丁表:
        if 补丁.get('subtree') is True and 补丁.get('status')!='retired':
            raise 记录无效('subtree 为真时必须把状态设为 retired，并写明原因')
        if 补丁['id'] in 见过:
            raise 记录无效('任务 '+补丁['id']+' 重复')
        见过.add(补丁['id'])
        之前=任务表.get(补丁['id'])
        完成=_取出完成(补丁,之前)
        if 完成[0]>完成[1]:
            raise 记录无效('已完成单位不能超过总单位')
        状态=_推出状态(补丁,之前,完成)
        _要求说明(补丁,之前,状态,来源)
        if 之前 is not None and 之前['status']=='retired' and 'status' not in 补丁:
            raise 记录无效('恢复任务必须显式给出状态')
        任务=校验任务({
            'id':补丁['id'],
            'parent':补丁['parent'] if 'parent' in 补丁 else _原父(之前),
            'title':补丁['title'] if 'title' in 补丁 else _原标题(之前),
            'description':补丁.get('description',_原文本(之前,'description')),
            'status':状态,
            'done':[完成[1],完成[1]] if 状态=='done' else 完成,
            'timeShare':补丁.get('timeShare',_原份额(之前)),
            'remaining':_推出剩余(补丁,之前,状态),
            'mode':补丁.get('mode',_原模式(之前)),
            'note':补丁.get('note',_原文本(之前,'note')),
            'details':补丁.get('details',_原文本(之前,'details')),
            'priority':None if 之前 is None else 之前['priority'],
            'history':[] if 之前 is None else list(之前['history']),
            'createdAt':时刻 if 之前 is None else 之前['createdAt'],
            'updatedAt':时刻,
        })
        if 状态=='pending' and 任务['done'][0]!=0:
            raise 记录无效('待开始的任务不能有已完成单位')
        if 状态=='done' and 'remaining' in 补丁 and 补丁['remaining']!=0:
            raise 记录无效('已完成的任务没有剩余工作')
        任务表[任务['id']]=任务
    #超上限、环、退休子树、退休父级和派生组都在返回前处理
    if len(任务表)>上限:
        raise 记录无效('每棵树最多 '+str(上限)+' 条任务')
    _拒绝环(任务表)
    _退休子树(任务表,补丁表,时刻)
    _拒绝退休父级(任务表)
    _派生组(任务表,补丁表)
    #度量推出来的状态和任务上写的不一致时，改用度量结果
    结果=list(任务表.values())
    度量=度量全部(结果)
    改后=[]
    for 任务 in 结果:
        一项=度量.get(任务['id'])
        if 一项 is None or 一项['status']==任务['status']:
            改后.append(任务)
        else:
            下一=dict(任务)
            下一['status']=一项['status']
            改后.append(下一)
    return 改后


def _取出完成(补丁,之前):
    '没写完成度就沿用旧值，新任务默认还没开始'
    if 'done' in 补丁:
        return list(补丁['done'])
    if 之前 is None:
        return [0,1]
    return list(之前['done'])


def _推出状态(补丁,之前,完成):
    '显式状态优先。只改完成度时，满了算完成，有进展算进行中'
    if 'status' in 补丁:
        return 补丁['status']
    if 'done' not in 补丁:
        if 之前 is None:
            return 'pending'
        return 之前['status']
    if 完成[0]==完成[1]:
        return 'done'
    if 完成[0]>0:
        return 'active'
    return 'pending'


def _要求说明(补丁,之前,状态,来源):
    '改状态、完成度、父级、权重或剩余时，已有任务必须写说明'
    说明=补丁.get('note')
    有说明=isinstance(说明,str) and 说明.strip()!=''
    if 之前 is not None and (
        'status' in 补丁 or 'done' in 补丁 or 'parent' in 补丁
        or 'timeShare' in 补丁 or 'remaining' in 补丁
    ) and not 有说明:
        raise 记录无效('任务 '+补丁['id']+' 需要一条说明来解释这次更改')
    if 来源=='edit' and 状态 in ('blocked','paused','retired') and not 有说明:
        if 之前 is None or 之前['status']!=状态:
            raise 记录无效('任务 '+补丁['id']+' 需要原因')


def _原父(之前):
    '新任务默认在根上'
    if 之前 is None:
        return None
    return 之前['parent']


def _原标题(之前):
    '更新必须已经有标题。新任务由校验拒绝空标题'
    if 之前 is None:
        return None
    return 之前['title']


def _原文本(之前,键):
    '没写就沿用，新任务用空串'
    if 之前 is None:
        return ''
    return 之前[键]


def _原份额(之前):
    '新任务权重默认 1'
    if 之前 is None:
        return 1
    return 之前['timeShare']


def _原模式(之前):
    '新任务默认串行'
    if 之前 is None:
        return 'serial'
    return 之前['mode']


def _推出剩余(补丁,之前,状态):
    '完成的任务剩余是 0。没写就沿用，新任务未知'
    if 状态=='done':
        return 0
    if 'remaining' in 补丁:
        return 补丁['remaining']
    if 之前 is None:
        return None
    return 之前['remaining']


def _拒绝环(任务表):
    '父链必须在这棵树里，并且不能绕回自己'

    def 父级(标识):
        '缺父级就是坏图'
        祖先=任务表.get(标识)
        if 祖先 is None:
            raise 记录无效('未知父级 '+标识)
        return 祖先['parent']

    for 任务 in 任务表.values():
        见过={任务['id']}
        父=任务['parent']
        while 父 is not None:
            if 父 in 见过:
                raise 记录无效('任务树里有环')
            见过.add(父)
            父=父级(父)


def _退休子树(任务表,补丁表,时刻):
    'subtree 为真时，后代跟着退出计划'
    for 补丁 in 补丁表:
        if 补丁.get('status')!='retired' or not 补丁.get('subtree'):
            continue
        for 任务 in list(任务表.values()):
            父=任务['parent']
            while 父 is not None:
                if 父==补丁['id']:
                    下一=dict(任务)
                    下一['status']='retired'
                    下一['updatedAt']=时刻
                    任务表[任务['id']]=下一
                    break
                祖先=任务表.get(父)
                父=None if 祖先 is None else 祖先['parent']


def _拒绝退休父级(任务表):
    '还在计划里的任务不能挂在已退出的父级下面'
    for 任务 in 任务表.values():
        if 任务['status']=='retired' or 任务['parent'] is None:
            continue
        父=任务表.get(任务['parent'])
        if 父 is not None and 父['status']=='retired':
            raise 记录无效('请把整支退出计划，或先把子任务移走')


def _派生组(任务表,补丁表):
    '有未退出子任务的组，进度和状态只能从叶子来'
    for 任务 in list(任务表.values()):
        if 任务['status']=='retired':
            continue
        有子=False
        for 子 in 任务表.values():
            if 子['parent']==任务['id'] and 子['status']!='retired':
                有子=True
                break
        if not 有子:
            continue
        补丁=None
        for 项 in 补丁表:
            if 项['id']==任务['id']:
                补丁=项
                break
        if 补丁 is not None and (
            'done' in 补丁 or 'remaining' in 补丁 or 'status' in 补丁
        ):
            raise 记录无效(
                '组 '+任务['id']+' 的进度和状态来自子任务。'
                '请保留这个组，只改它的叶子。'
            )
        下一=dict(任务表[任务['id']])
        下一['done']=[0,1]
        下一['remaining']=None
        任务表[任务['id']]=下一
