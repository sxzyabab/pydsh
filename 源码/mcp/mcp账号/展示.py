'把 mcp 管理器的服务器状态映射成插件页要显示的区块。连接器自己的文本随登记项给出'

__all__=['映射阶段','组装展示','组装区块文案']


def 映射阶段(阶段):
    '授权结束阶段映射成插件页的结果词'
    if 阶段=='authorized':
        return 'succeeded'
    if 阶段=='cancelled':
        return 'cancelled'
    return 'failed'


def _连接中(状态,细节,按钮):
    '在途区块：一个状态、一个角标、一行细节与按钮'
    return {
        'phase':'connecting',
        'status':状态,
        'badge':'连接中',
        'detail':细节,
        'buttons':按钮,
        'notes':[],
    }


def _不可用(可重试,失败):
    '不可用区块。可重试时给一个重试按钮'
    按钮=[]
    if 可重试:
        按钮=[{'label':'重试','command':{'kind':'start','operation':'retry'}}]
    区块={
        'phase':'unavailable',
        'status':'暂时无法连接',
        'badge':'暂时无法连接',
        'detail':'已保留现有授权，可以稍后重试。',
        'buttons':按钮,
        'notes':[],
    }
    区块.update(失败)
    return 区块


def _重连细节(原因,文案):
    '按授权原因给一行重连说明'
    if 原因=='rejected':
        return 文案['detail']['rejected']
    if 原因=='scope':
        return 文案['detail']['scope']
    if 原因=='expired':
        return '授权已过期，请重新连接。'
    return '授权与当前设置不再匹配，请重新连接。'


def 组装区块文案(文案):
    '区块固定文案：连接器自己的标题与激活提示，外加授权的完成位置'
    return {
        'title':文案['title'],
        'hint':'授权需要在运行 DSH 的这台电脑上的浏览器中完成。',
        'activation':{
            'title':文案['activation']['title'],
            'body':文案['activation']['body'],
            'connect':文案['connect'],
        },
    }


def 组装展示(视图,文案):
    '按管理器状态与最近授权给出区块显示'
    服务器=视图['account']

    # 账号视图还没有时，先停在检查阶段
    if 服务器 is None:
        return {'phase':'checking','status':'正在检查连接','buttons':[],'notes':[]}
    授权=服务器['authorization'] if 'authorization' in 服务器 else None
    阶段=None if 授权 is None else 授权['phase']

    # 授权流程未结束时，按是否要打开浏览器分两档
    if 阶段=='waiting-browser':
        return _连接中('等待你在浏览器中确认',文案['detail']['waitingBrowser'],[
            {'label':'打开授权页面','command':{'kind':'open'},'variant':'primary'},
            {'label':'取消','command':{'kind':'cancel'},'variant':'ghost'},
        ])
    if 阶段 in ('starting','exchanging','committing'):
        return _连接中('正在连接',文案['detail']['authorizing'],[
            {'label':'取消','command':{'kind':'cancel'},'variant':'ghost'},
        ])
    失败={}
    if 阶段=='failed':
        失败={'failure':{'text':'授权未完成，请重试'}}
    状态=服务器['status']
    状态名=状态['state']

    # 服务器已连通时，允许重新授权或退出
    if 状态名=='connected':
        退出='退出登录'
        return {
            'phase':'connected',
            'status':'已连接',
            'badge':'已连接',
            'detail':文案['detail']['connected'],
            'notes':[],
            'buttons':[
                {'label':'重新授权','command':{'kind':'start','operation':'connect'}},
                {
                    'label':退出,
                    'command':{'kind':'start','operation':'sign-out'},
                    'confirm':{
                        'title':文案['signOut']['title'],
                        'body':文案['signOut']['body'],
                        'label':退出,
                    },
                },
            ],
        }

    # 连接动作还在进行时，只显示进行中
    if 状态名 in ('connecting','reconnecting'):
        return _连接中('正在连接',文案['detail']['connecting'],[])

    # 需要用户授权时，按有没有凭据换文案
    if 状态名=='waiting-authorization':
        缺凭据=状态.get('reason')=='missing'
        连接命令={'kind':'start','operation':'connect'}
        if 缺凭据:
            标题,角标,细节,按钮词=('未连接','未连接',文案['detail']['disconnected'],文案['connect'])
        else:
            标题,角标,细节,按钮词=('需要重新连接','需要重新连接',_重连细节(状态['reason'],文案),'重新连接')
        区块={
            'phase':'disconnected',
            'status':标题,
            'badge':角标,
            'detail':细节,
            'buttons':[{'label':按钮词,'command':连接命令,'variant':'primary'}],
            'connect':连接命令,
            'notes':[],
        }
        区块.update(失败)
        return 区块

    # 服务器不再可用时，按原因决定能不能重试
    if 状态名=='closed':
        return _不可用(True,失败)
    if 状态名 in ('waiting-credentials','disabled'):
        return _不可用(False,失败)
    if 状态名=='failed':
        原因=状态.get('reason')
        return _不可用(原因!='cleanup' and 原因!='unclosed-generation',失败)
    return _不可用(False,失败)
