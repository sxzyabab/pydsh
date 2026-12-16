'''连接器的记录摊成界面读的视图，以及回复智能体那份草稿的校验
视图是 dict，键名保持连接器原文；界面只读字段，不再回头问连接器
'''
__all__=['机器人视图','快照之','草稿空','草稿问题','草稿之','合并草稿','可写准入']

派发字段=('agentPreset','provider','model','cwd')


def 机器人视图(连接器,记录):
    '一条已存机器人摊成界面读的值。密钥从不在这里出现，选项只留界面能读的三类标量'
    标识=记录['id']
    选项={}
    for 键,值 in 记录['options'].items():
        if isinstance(值,(str,int,float,bool)):
            选项[键]=值
    派发=记录['access']['dispatch']
    视图派发=None if 派发 is None else dict(派发)#整份带出去：更新要把它原样带回去，其余键界面不编辑
    创建者=记录['owner']
    视图={
        'id':标识,
        'platform':记录['platform'],
        'label':记录['label'],
        'appId':记录['appId'],
        'enabled':记录['enabled'],
        'options':选项,
        'access':{
            'chats':list(记录['access']['chats']),
            'users':list(记录['access']['users']),
            'writable':记录['access']['writable'],
            'dispatch':派发视图,
        },
        'state':连接器.机器人状态(标识),
        'createdAt':记录['createdAt'],
        'updatedAt':记录['updatedAt'],
    }
    if 创建者 is not None:
        视图['owner']=创建者
        头像=连接器.用户头像(标识,创建者)
        if 头像 is not None:
            视图['ownerAvatar']=头像
    return 视图


def 快照之(连接器):
    '平台清单与全部机器人。一次读齐，页面这一轮只读它'
    return {
        '平台':连接器.平台标识表(),
        '机器人':[机器人视图(连接器,记录) for 记录 in 连接器.列出机器人()],
    }


################################ 回复智能体 ################################


def 草稿空(草稿):
    '四个字段都是空白。空白草稿表示这个机器人暂时没有回复智能体'
    for 键 in 派发字段:
        if 草稿[键].strip()!='':
            return False
    return True


def 整理草稿(草稿):
    '去掉四个字段两端的空白'
    return {键:草稿[键].strip() for 键 in 派发字段}


def 草稿问题(草稿):
    '一份草稿该拒绝的原因。空草稿不算问题；只填一部分是不完整；工作目录不是绝对路径是另一种'
    if 草稿空(草稿):
        return None
    整理=整理草稿(草稿)
    for 键 in 派发字段:
        if 整理[键]=='':
            return '请选择 Agent 预设、模型和工作目录'
    路径=整理['cwd']
    绝对=路径.startswith('/') or 路径.startswith('\\\\') or (
        len(路径)>=3 and 路径[0].isalpha() and 路径[1]==':' and 路径[2] in ('\\','/'))
    if 绝对:
        return None
    return '工作目录必须是绝对路径'


def 草稿之(草稿):
    '一份合格的草稿交给连接器的形态。空草稿交 None，表示去掉回复智能体'
    if 草稿空(草稿):
        return None
    return 整理草稿(草稿)


def 合并草稿(机器人,草稿):
    '''编辑时交给连接器的派发：四个字段用新值，其余键保留连接器已有的那一份。
    连接器只照单保存，不会替界面补齐投递方式、提示词与工具限制'''
    新值=草稿之(草稿)
    if 新值 is None:
        return None
    原=机器人['access'].get('dispatch')
    if 原 is None:
        return 新值
    合并=dict(原)
    合并.update(新值)
    return 合并


def 可写准入(机器人,种类):
    '''编辑对话框选的那一种准入换成连接器的字段。
    owner 只在机器人有创建者时才由对话框提供；limited 保留原名单；anyone 清空名单。
    机器人自己的智能体永远有权限往准入聊天里发，所以三个分支都是可写'''
    if 种类=='owner':
        return {'users':[机器人['owner']],'chats':[],'writable':True}
    if 种类=='anyone':
        return {'users':[],'chats':[],'writable':True}
    return {
        'users':list(机器人['access']['users']),
        'chats':list(机器人['access']['chats']),
        'writable':True,
    }
