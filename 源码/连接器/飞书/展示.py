'飞书插件页展示与固定中文文案'

__all__=['飞书包名','操作表','区块文案','展示账号']

飞书包名='@deepseek-ai/dsh-feishu'
检查={'kind':'start','operation':'check'}
链接应用={'kind':'start','operation':'link-app'}
登录={'kind':'start','operation':'sign-in'}
退出={'kind':'start','operation':'sign-out'}

操作表=[
    {'kind':'check'},
    {'kind':'link-app','notice':'飞书应用已关联'},
    {'kind':'sign-in','notice':'飞书已连接'},
    {'kind':'sign-out','notice':'已退出飞书登录'},
]

区块文案={
    'title':'飞书账号',
    'hint':'授权需要在运行 DSH 的这台电脑上的浏览器中完成。',
    'activation':{
        'title':'连接飞书账号',
        'body':'飞书插件已开启。关联应用并登录后，就可以在对话中使用它。',
        'connect':'关联应用',
    },
}

def 展示账号(视图):
    '按账号状态给出插件页区块'
    #检查进行中时只报检查，不给操作按钮
    账号=视图['account']
    操作=视图.get('operation')
    if 操作 is not None and 操作.get('kind')=='check':
        return {'phase':'checking','status':'正在检查连接','buttons':[],'notes':[]}
    #其余进行中阶段给出授权或取消
    if 操作 is not None:
        按钮=[]
        if 操作.get('authorizationUrl'):
            按钮.append({'label':'打开授权页面','command':{'kind':'open'},'variant':'primary'})
        if 操作.get('cancellable'):
            按钮.append({'label':'取消','command':{'kind':'cancel'},'variant':'ghost'})
        阶段=操作.get('phase')
        if 阶段=='configuring':
            状态,细节='正在配置应用','在打开的页面中创建或选择飞书应用。'
        elif 阶段=='authorizing':
            状态,细节='正在授权','在打开的页面中确认登录。'
        elif 阶段=='signing-out':
            状态,细节='正在退出登录',None
        else:
            状态,细节='正在连接',None
        块={'phase':'connecting','status':状态,'badge':'连接中','buttons':按钮,'notes':[]}
        if 细节 is not None:
            块['detail']=细节
        return 块
    #没有进行中操作时，按账号状态给静态区块
    失败={}
    结果=视图.get('result')
    if 结果 is not None and 结果.get('outcome')=='failed':
        失败={'failure':{'text':'操作未完成，请重试'}}
    状态名=账号.get('state')
    if 状态名=='unchecked':
        return {'phase':'checking','status':'正在检查连接','buttons':[],'notes':[]}
    if 状态名=='unconfigured':
        return {
            'phase':'disconnected','status':'未连接','badge':'未连接',
            'buttons':[{'label':'关联应用','command':链接应用,'variant':'primary'}],
            'connect':链接应用,'detail':'先关联一个飞书应用，再登录。','notes':[],**失败,
        }
    应用注=[{
        'text':'已关联应用 '+账号.get('appId',''),
        'button':{
            'label':'更换应用','command':链接应用,'variant':'ghost',
            'confirm':{'title':'更换飞书应用？','body':'将替换当前应用配置与登录。','label':'更换应用'},
        },
    }]
    if 状态名=='signed-out':
        return {
            'phase':'disconnected','status':'未连接','badge':'未连接',
            'buttons':[{'label':'登录','command':登录,'variant':'primary'}],
            'connect':登录,'detail':'应用已关联，登录后即可在对话中使用。','notes':应用注,**失败,
        }
    if 状态名=='unverified':
        return {
            'phase':'unavailable','status':'暂时无法连接','badge':'暂时无法连接',
            'buttons':[{'label':'重试','command':检查}],
            'detail':'账号状态异常，请重试检查。','notes':应用注,**失败,
        }
    if 状态名=='connected':
        名=账号.get('userName')
        return {
            'phase':'connected','status':'已连接','badge':'已连接',
            'buttons':[{
                'label':'退出登录','command':退出,
                'confirm':{'title':'退出飞书登录？','body':'退出后对话中无法使用飞书，直到再次登录。','label':'退出登录'},
            }],
            'detail':('已登录为 '+名) if 名 else '可以在对话中直接请 Agent 使用飞书。',
            'notes':应用注,**失败,
        }
    raise ValueError('feishu: unknown account state '+str(状态名))
