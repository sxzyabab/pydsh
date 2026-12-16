'腾讯会议插件页展示与固定中文文案'

__all__=['腾讯会议包名','操作表','区块文案','展示账号']

腾讯会议包名='@deepseek-ai/dsh-tencent-meeting'
检查={'kind':'start','operation':'check'}
登录={'kind':'start','operation':'sign-in'}
退出={'kind':'start','operation':'sign-out'}

操作表=[
    {'kind':'check'},
    {'kind':'sign-in','notice':'腾讯会议已连接'},
    {'kind':'sign-out','notice':'已退出腾讯会议登录'},
]

区块文案={
    'title':'腾讯会议账号',
    'hint':'腾讯会议账号与这台电脑终端里的 tmeet 共用；关闭插件不会退出登录。',
    'activation':{
        'title':'连接腾讯会议账号',
        'body':'腾讯会议插件已开启。连接你的腾讯会议账号后，就可以在对话中使用它。',
        'connect':'连接腾讯会议',
    },
}

def 技能注释(技能):
    if 技能=='installed':
        return []
    if 技能=='downloading':
        return [{'text':'正在从 GitHub 下载腾讯会议技能，下载完成后即可在对话中使用。'}]
    if 技能=='failed':
        return [{'text':'腾讯会议技能没能下载，Agent 暂时用不了腾讯会议的子指南。请确认这台电脑能访问 GitHub，然后重试。','button':{'label':'重试','command':检查}}]
    raise ValueError('tencent-meeting: unknown skills state '+str(技能))

def 展示账号(视图):
    '按账号与技能下载状态给出插件页区块'
    #检查进行中时只报检查
    注释=技能注释(视图['account']['skills'])
    操作=视图.get('operation')
    if 操作 is not None and 操作.get('kind')=='check':
        return {'phase':'checking','status':'正在检查连接','buttons':[],'notes':注释}
    #登录或退出进行中时给出授权页面和取消
    if 操作 is not None:
        阶段=操作.get('phase')
        if 操作.get('kind')=='sign-out':
            状态文='正在退出登录'
        elif 阶段=='authorizing':
            状态文='等待在腾讯会议页面授权'
        else:
            状态文='正在连接'
        授权中=状态文=='等待在腾讯会议页面授权' and 操作.get('authorizationUrl')
        按钮=[]
        if 授权中:
            按钮.append({'label':'打开腾讯会议页面','command':{'kind':'open'},'variant':'primary'})
        if 操作.get('cancellable'):
            按钮.append({'label':'取消','command':{'kind':'cancel'},'variant':'ghost'})
        块={'phase':'connecting','status':状态文,'badge':'连接中','buttons':按钮,'notes':注释}
        if 授权中:
            块['detail']='在打开的腾讯会议页面中确认授权，完成后回到这里查看结果。页面没有打开时，点击“打开腾讯会议页面”。'
        return 块
    #没有进行中操作时，按未检查、未验证、未登录、已连接分块
    失败={}
    if 视图.get('result') is not None and 视图['result'].get('outcome')=='failed':
        失败={'failure':{'text':'操作未完成，请重试'}}
    不可用={
        'phase':'unavailable','status':'暂时无法确认登录状态','badge':'待确认',
        'buttons':[{'label':'重试','command':检查}],
        'detail':'已保留现有登录，可以稍后重试。','notes':注释,**失败,
    }
    状态名=视图['account'].get('state')
    if 状态名=='unchecked':
        return 不可用 if 失败 else {'phase':'checking','status':'正在检查连接','buttons':[],'notes':注释}
    if 状态名=='unverified':
        return 不可用
    if 状态名=='signed-out':
        return {
            'phase':'disconnected','status':'未连接','badge':'未连接',
            'buttons':[{'label':'连接腾讯会议','command':登录,'variant':'primary'}],
            'connect':登录,'detail':'登录腾讯会议账号后，就可以在对话中使用会议、录制、纪要和会议报告等功能。',
            'notes':注释,**失败,
        }
    if 状态名=='connected':
        名=视图['account'].get('userName','')
        return {
            'phase':'connected','status':'已连接','badge':'已连接',
            'buttons':[{
                'label':'退出登录','command':退出,
                'confirm':{'title':'退出腾讯会议登录？','body':'将退出 tmeet 的登录，这台电脑终端里的 tmeet 也会一起退出。','label':'退出登录'},
            }],
            'detail':'已登录为 '+名+'。可以在对话中直接请 Agent 使用腾讯会议。',
            'notes':注释,**失败,
        }
    raise ValueError('tencent-meeting: unknown account state '+str(状态名))
