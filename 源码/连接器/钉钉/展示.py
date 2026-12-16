'钉钉插件页展示与固定中文文案'

__all__=['钉钉包名','操作表','区块文案','展示账号']

钉钉包名='@deepseek-ai/dsh-dingtalk'
检查={'kind':'start','operation':'check'}
登录={'kind':'start','operation':'sign-in'}
退出={'kind':'start','operation':'sign-out'}

操作表=[
    {'kind':'check'},
    {'kind':'sign-in','notice':'钉钉已连接'},
    {'kind':'sign-out','notice':'已退出钉钉登录'},
]

区块文案={
    'title':'钉钉账号',
    'hint':'钉钉账号与这台电脑终端里的 dws 共用；关闭插件不会退出登录。',
    'activation':{
        'title':'连接钉钉账号',
        'body':'钉钉插件已开启。连接你的钉钉账号后，就可以在对话中使用它。',
        'connect':'连接钉钉',
    },
}

def 已连接细节(账号):
    名=账号.get('userName')
    组织=账号.get('corpName')
    if 名 is None:
        return '可以在对话中直接请 Agent 使用钉钉。'
    if 组织 is None:
        return '已登录为 '+名+'。可以在对话中直接请 Agent 使用钉钉。'
    return '已登录为 '+组织+' 的 '+名+'。可以在对话中直接请 Agent 使用钉钉。'

def 展示账号(视图):
    '按 dws 账号状态给出插件页区块'
    #检查进行中时区分下载和普通检查
    账号=视图['account']
    操作=视图.get('operation')
    if 操作 is not None and 操作.get('kind')=='check':
        下载中=操作.get('phase')=='downloading'
        按钮=[{'label':'取消','command':{'kind':'cancel'},'variant':'ghost'}] if 操作.get('cancellable') else []
        return {
            'phase':'checking',
            'status':'正在下载 dws 及其技能' if 下载中 else '正在检查连接',
            'buttons':按钮,'notes':[],
        }
    #其余进行中操作给出授权或取消
    if 操作 is not None:
        if 操作.get('kind')=='sign-out':
            状态文='正在退出登录'
        elif 操作.get('phase')=='authorizing':
            状态文='等待在钉钉页面授权'
        else:
            状态文='正在连接'
        授权中=状态文=='等待在钉钉页面授权' and 操作.get('authorizationUrl')
        按钮=[]
        if 授权中:
            按钮.append({'label':'打开授权页面','command':{'kind':'open'},'variant':'primary'})
        if 操作.get('cancellable'):
            按钮.append({'label':'取消','command':{'kind':'cancel'},'variant':'ghost'})
        块={'phase':'connecting','status':状态文,'badge':'连接中','buttons':按钮,'notes':[]}
        if 授权中:
            块['detail']='在打开的钉钉页面中扫码确认，完成后回到这里查看结果。页面没有打开时，点击“打开授权页面”。'
        return 块
    #失败文案随操作种类变，再按账号状态给静态区块
    结果=视图.get('result')
    失败了=结果 is not None and 结果.get('outcome')=='failed'
    失败={}
    if 失败了:
        文='登录未完成，请重试。如果组织还没有开启 CLI 访问，请联系组织管理员开启，或在授权页申请。' if 结果.get('kind')=='sign-in' else '操作未完成，请重试'
        失败={'failure':{'text':文}}
    def 不可用(缺失):
        return {
            'phase':'unavailable','status':'暂时无法确认登录状态','badge':'待确认',
            'buttons':[{'label':'重试','command':检查}],
            'detail':'没能下载 dws 或它的技能，请检查网络或代理后重试。' if 缺失 else '已保留现有登录，可以稍后重试。',
            'notes':[],**失败,
        }
    状态名=账号.get('state')
    if 状态名=='unchecked':
        return 不可用(False) if 失败了 else {'phase':'checking','status':'正在检查连接','buttons':[],'notes':[]}
    if 状态名=='not-installed':
        return 不可用(True)
    if 状态名=='unverified':
        return 不可用(False)
    if 状态名=='signed-out':
        return {
            'phase':'disconnected','status':'未连接','badge':'未连接',
            'buttons':[{'label':'连接钉钉','command':登录,'variant':'primary'}],
            'connect':登录,
            'detail':'登录已加入组织的钉钉账号后，就可以在对话中使用日程、待办、文档、AI 表格、群聊和通讯录等功能。组织管理员需要先在钉钉开发者后台开启 CLI 访问；未开启时，可以在授权页向管理员申请。',
            'notes':[],**失败,
        }
    if 状态名=='connected':
        return {
            'phase':'connected','status':'已连接','badge':'已连接',
            'buttons':[
                {'label':'登录其他组织','command':登录},
                {
                    'label':'退出登录','command':退出,
                    'confirm':{
                        'title':'退出钉钉登录？',
                        'body':'将退出当前钉钉账号，这台电脑终端里的 dws 也会退出这个账号；本机登录的其他组织账号不受影响。',
                        'label':'退出登录',
                    },
                },
            ],
            'detail':已连接细节(账号),'notes':[],**失败,
        }
    raise ValueError('dingtalk: unknown account state '+str(状态名))
