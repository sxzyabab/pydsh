'任务视图的纯派生：就绪性与写范围重叠警告。任务板与投影共用同一份判据'
__all__=['任务就绪','投影任务视图']


def 任务就绪(状态,任务):
    '当前全部 blocker 是否已完成'
    for 标识 in 任务.blockedBy:
        命中=next((候选 for 候选 in 状态['tasks'] if 候选.id==标识),None)
        if 命中 is None or 命中.status!='completed':
            return False
    return True


def 投影任务视图(状态,任务):
    '''带 owner 名、就绪性与写入范围重叠警告的任务视图。

    提交方可在追加前传入自己的前置状态：任务的阻塞关系与其他任务写范围不会因这次追加而变'''
    #进行中的其它任务，写范围相同或互为前缀就算重叠
    警告={
        f'write scopes overlap with {其它.id}'
        for 其它 in 状态['tasks']
        if 其它.id!=任务.id and 其它.status=='in_progress'
        and any(左==右 or 左.startswith(右+'/') or 右.startswith(左+'/')
            for 左 in 任务.writeScopes for 右 in 其它.writeScopes)
    }
    #pending 且全部 blocker 完成才就绪
    视图={
        'id':任务.id,
        'revision':任务.revision,
        'subject':任务.subject,
        'description':任务.description,
        'status':任务.status,
        'blockedBy':list(任务.blockedBy),
        'writeScopes':list(任务.writeScopes),
        'ready':任务.status=='pending' and 任务就绪(状态,任务),
        'writeScopeWarnings':sorted(警告),
    }
    #没有 owner 就不写 owner 键
    if 任务.ownerId is not None:
        视图['ownerId']=任务.ownerId
    if 任务.ownerName is not None:
        视图['ownerName']=任务.ownerName
    return 视图
