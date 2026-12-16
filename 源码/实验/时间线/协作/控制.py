'用户的暂停和继续。经过的等待只允许再请求一次，不能当成成功或失败'
__all__=['控制等待毫秒','控制目标重叠','待定控制','调和控制']

控制等待毫秒=2*60000


def 控制目标重叠(左,右,树表):
    '两条请求是否碰到同一支工作'
    if 左['kind']=='report' or 右['kind']=='report' or 左['tree']!=右['tree']:
        return False
    if 左['kind']=='tree' or 右['kind']=='tree':
        return True
    树=None
    for 项 in 树表:
        if 项['id']==左['tree']:
            树=项
            break

    def 包含(父标识,子标识):
        '子任务是否落在这个父级下面，含它自己'
        见过=set()
        标识=子标识
        while 标识 is not None and 标识 not in 见过:
            if 标识==父标识:
                return True
            见过.add(标识)
            标识=_父级(树,标识)
        return False

    return 包含(左['task'],右['task']) or 包含(右['task'],左['task'])


def 待定控制(批注表,目标,树表,现在):
    '还在确认窗口里的最新请求'
    for 项 in reversed(批注表):
        控制=项.get('control')
        if 控制 is None or 控制['outcome'] is not None:
            continue
        if 现在-项['createdAt']>=控制等待毫秒:
            continue
        if 控制目标重叠(项['target'],目标,树表):
            return 项
    return None


def 调和控制(批注,树表,时刻):
    '回执只确认计划里记下的状态，不证明外面的副作用已经停了'
    #没有控制、目标是报告，或已有非回答结局时原样返回
    控制=批注.get('control')
    目标=批注['target']
    if 控制 is None or 目标['kind']=='report':
        return 批注
    结局=控制['outcome']
    if 结局 is not None and 结局['status']!='answered':
        return 批注
    #按范围内叶子判断不可用、已完成、已暂停或已继续
    树=None
    for 项 in 树表:
        if 项['id']==目标['tree']:
            树=项
            break
    叶子=None if 树 is None else _范围内叶子(树,目标)
    未完成=[] if 叶子 is None else [任务 for 任务 in 叶子 if 任务['status']!='done']
    if 叶子 is None or len(叶子)==0:
        状态='unavailable'
    elif len(未完成)==0:
        状态='completed'
    elif 控制['action']=='pause':
        if all(任务['status']=='paused' or 任务['status']=='blocked' for 任务 in 未完成):
            状态='applied'
        else:
            状态=None
    elif any(任务['status']=='active' for 任务 in 未完成):
        状态='applied'
    else:
        状态=None
    #还对不上就留着原批注，对上了才写下结局时刻
    if 状态 is None:
        return 批注
    下一=dict(批注)
    下一控制=dict(控制)
    下一控制['outcome']={'status':状态,'at':max(批注['createdAt'],时刻)}
    下一['control']=下一控制
    return 下一


def _父级(树,标识):
    '找不到任务就断掉这条链'
    if 树 is None:
        return None
    for 任务 in 树['tasks']:
        if 任务['id']==标识:
            return 任务['parent']
    return None


def _范围内叶子(树,目标):
    '按叶子算，不把组上的暂停标签当成整支已经停下'
    if 目标['kind']=='task':
        还在=False
        for 任务 in 树['tasks']:
            if 任务['id']==目标['task'] and 任务['status']!='retired':
                还在=True
                break
        if not 还在:
            return None
    标识集=set()
    if 目标['kind']=='task':
        标识集.add(目标['task'])
    大小=-1
    while 大小!=len(标识集):
        大小=len(标识集)
        for 任务 in 树['tasks']:
            if 任务['parent'] is not None and 任务['parent'] in 标识集:
                标识集.add(任务['id'])
    父级=set()
    for 任务 in 树['tasks']:
        if 任务['status']!='retired':
            父级.add(任务['parent'])
    叶子=[]
    for 任务 in 树['tasks']:
        if 任务['status']=='retired' or 任务['id'] in 父级:
            continue
        if 目标['kind']=='tree' or 任务['id'] in 标识集:
            叶子.append(任务)
    return 叶子
