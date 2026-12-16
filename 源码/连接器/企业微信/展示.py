'企业微信插件页展示与固定中文文案'

__all__=['企业微信包名','操作表','区块文案','展示账号']

企业微信包名='@deepseek-ai/dsh-wecom'
检查={'kind':'start','operation':'check'}
连接={'kind':'start','operation':'connect'}

操作表=[
    {'kind':'check'},
    {'kind':'connect','notice':'企业微信已授权'},
]

区块文案={
    'title':'企业微信授权',
    'hint':'授权与这台电脑终端里的 wecom-cli 共用；关闭插件不会解除授权。',
    'activation':{
        'title':'连接企业微信',
        'body':'企业微信插件已开启。扫码授权后，就可以在对话中使用它。',
        'connect':'连接企业微信',
    },
}

def 技能注释(技能):
    if 技能=='installed':
        return []
    if 技能=='downloading':
        return [{'text':'正在从 GitHub 下载企业微信技能，下载完成后即可在对话中使用。'}]
    if 技能=='failed':
        return [{'text':'企业微信技能没能下载，Agent 暂时用不了企业微信的子指南。请确认这台电脑能访问 GitHub，然后重试。','button':{'label':'重试','command':检查}}]
    raise ValueError('wecom: unknown skills state '+str(技能))

def 展示账号(视图):
    '按授权与技能下载状态给出插件页区块'
    #检查进行中时只报检查
    注释=技能注释(视图['account']['skills'])
    操作=视图.get('operation')
    if 操作 is not None and 操作.get('kind')=='check':
        return {'phase':'checking','status':'正在检查授权','buttons':[],'notes':注释}
    #扫码或确认进行中时给出打开页面和取消
    if 操作 is not None:
        按钮=[]
        if 操作.get('authorizationUrl'):
            按钮.append({'label':'打开扫码页面','command':{'kind':'open'},'variant':'primary'})
        if 操作.get('cancellable'):
            按钮.append({'label':'取消','command':{'kind':'cancel'},'variant':'ghost'})
        块={
            'phase':'connecting',
            'status':'等待扫码授权' if 操作.get('phase')=='authorizing' else '正在确认授权',
            'badge':'授权中','buttons':按钮,'notes':注释,
        }
        if 操作.get('authorizationUrl'):
            块['detail']='在打开的页面中用企业微信扫码并确认，完成后回到这里查看结果。页面没有打开时，点击“打开扫码页面”。'
        return 块
    #没有进行中操作时，按未检查、未授权、已授权分块
    失败={}
    if 视图.get('result') is not None and 视图['result'].get('outcome')=='failed':
        失败={'failure':{'text':'操作未完成，请重试'}}
    状态名=视图['account'].get('state')
    if 状态名=='unchecked':
        if not 失败:
            return {'phase':'checking','status':'正在检查授权','buttons':[],'notes':注释}
        return {
            'phase':'unavailable','status':'暂时无法读取授权状态','badge':'待确认',
            'buttons':[{'label':'重试','command':检查}],
            'detail':'没能读取 wecom-cli 的授权状态，可以稍后重试。','notes':注释,**失败,
        }
    if 状态名=='unauthorized':
        return {
            'phase':'disconnected','status':'未授权','badge':'未授权',
            'buttons':[{'label':'连接企业微信','command':连接,'variant':'primary'}],
            'connect':连接,
            'detail':'用企业微信扫码绑定一个智能机器人。授权后，可以在对话中通过这个机器人使用企业微信的文档、日程、会议、待办和消息等功能。',
            'notes':注释,**失败,
        }
    if 状态名=='authorized':
        注=list(注释)
        机器人=视图['account'].get('botId')
        if 机器人 is not None:
            注=[{'text':'已绑定机器人：'+机器人},*注]
        return {
            'phase':'connected','status':'已授权','badge':'已授权',
            'buttons':[{
                'label':'更换机器人','command':连接,
                'confirm':{
                    'title':'更换机器人？',
                    'body':'将重新扫码绑定一个智能机器人，替换这台电脑上 wecom-cli 当前绑定的机器人，终端里的 wecom-cli 也一起更换。',
                    'label':'更换机器人',
                },
            }],
            'detail':'可以在对话中直接请 Agent 使用企业微信。',
            'notes':注,**失败,
        }
    raise ValueError('wecom: unknown account state '+str(状态名))
