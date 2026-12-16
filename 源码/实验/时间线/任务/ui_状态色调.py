'任务状态在界面上的色调。和进度条的 data-status 对应'
__all__=['状态色调','状态名']

状态色调={
    'pending':'neutral',
    'active':'info',
    'paused':'neutral',
    'blocked':'warning',
    'done':'success',
    'retired':'quiet',
}


def 状态名(状态):
    '协议状态对应的中文。不认识的标识原样返回，方便排错'
    名称={
        'pending':'待开始',
        'active':'进行中',
        'paused':'已暂停',
        'blocked':'已阻塞',
        'done':'已完成',
        'retired':'已移出计划',
    }
    if 状态 in 名称:
        return 名称[状态]
    return 状态
