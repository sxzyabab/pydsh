'任务图的一次原子修改、历史和加权进度。输入列表不会被改写'
__all__=['有效优先级','优先任务']


def 有效优先级(任务表):
    '用户优先级沿子树向下。子任务自己写了就盖过父级'
    按标识={任务['id']:任务 for 任务 in 任务表}
    结果={}

    def 访问(任务):
        '沿父链取最近的显式优先级'
        if 任务['id'] in 结果:
            return 结果[任务['id']]
        父=None if 任务['parent'] is None else 按标识.get(任务['parent'])
        if 任务['priority'] is not None:
            优先级=任务['priority']
        elif 父 is None:
            优先级=None
        else:
            优先级=访问(父)
        结果[任务['id']]=优先级
        return 优先级

    for 任务 in 任务表:
        访问(任务)
    return 结果


def 优先任务(树表,上限=12):
    '下一项工作只留短名单。完成的和故意不可用的不进队列'
    候选=[]
    for 树 in 树表:
        优先级=有效优先级(树['tasks'])
        父级=set()
        for 任务 in 树['tasks']:
            if 任务['status']!='retired':
                父级.add(任务['parent'])
        for 任务 in 树['tasks']:
            if 任务['id'] in 父级:
                continue
            if 任务['status']!='active' and 任务['status']!='pending':
                continue
            这一项=优先级.get(任务['id'])
            if 这一项 is None:
                continue
            候选.append({
                'tree':树['id'],
                'task':任务['id'],
                'title':任务['title'],
                'priority':这一项,
                'status':任务['status'],
            })
    候选.sort(key=_优先级键)
    return 候选[:上限]


def _优先级键(项):
    'P0 排在 P3 前面'
    return 项['priority']
