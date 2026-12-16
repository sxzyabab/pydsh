'''绑定界面的中文文案：平台名、运行状态、准入、回复的智能体、就绪问题与失败句
上游 locales.ts 是一份多语言字典，这里只留中文
'''
from ..即时通讯连接器 import 异常 as 连接器异常

__all__=[
    '平台名','机器人平台名','扫码指引','状态文','准入种类','准入文','智能体文',
    '是等待审批','问题文','失败文',
]

平台名表={
    'lark':'飞书 / Lark',
    'qq':'QQ',
}

等待审批码=('review','unreadable')

问题文表={
    'credentials':'平台拒绝了应用 ID 或密钥',
    'unpublished':'应用还没有已发布的版本',
    'scopes':'缺少必需的权限',
    'events':'未订阅消息事件',
    'callbacks':'未订阅卡片按钮回调',
    'review':'应用版本正在等待管理员审核，通过后即可使用',
    'unreadable':'暂时无法读取应用配置，权限申请可能仍在等待审批；通过后请重新检查',
}


def 平台名(标识):
    '平台 id 的中文名。不认识的平台照原样显示'
    return 平台名表.get(标识,标识)


def 机器人平台名(行):
    '机器人所在产品的名字。飞书与 Lark 共用一个平台，产品从选项里读'
    if 行['platform']!='lark':
        return 平台名(行['platform'])
    return 'Lark' if 行['options'].get('platform')=='lark' else '飞书'


def 扫码指引(平台):
    '扫这个码之后要做什么。平台自己的英文提示不显示'
    if 平台=='lark':
        return '用手机上的飞书或 Lark App 扫描此码，然后确认创建应用'
    if 平台=='qq':
        return '用手机 QQ 扫描此码，然后确认绑定机器人'
    return '用手机上的平台 App 扫描此码，然后确认'


def 状态文(状态):
    '运行状态的一句标签与它那颗点。失败的原因另起一行显示'
    种类=状态['kind']
    if 种类=='stopped':
        return ('已关闭','idle')
    if 种类=='unavailable':
        return ('平台未开启','warning')
    if 种类=='conflict':
        return ('由其他插件运行','error')
    if 种类=='starting':
        return ('正在启动','ongoing')
    if 种类=='failed':
        return ('失败','error')
    连接=状态.get('status')
    if 连接=='online':
        return ('在线','done')
    if 连接=='offline':
        return ('离线','warning')
    return ('正在连接','ongoing')


def 准入种类(行):
    '谁能跟它对话：任何人、只有创建者，或者一份名单'
    用户=行['access']['users']
    会话=行['access']['chats']
    if len(用户)==0 and len(会话)==0:
        return 'anyone'
    创建者=行.get('owner')
    if len(会话)==0 and len(用户)==1 and 创建者 is not None and 用户[0]==创建者:
        return 'owner'
    return 'limited'


def 准入文(行):
    '这一行上写的准入'
    种类=准入种类(行)
    if 种类=='anyone':
        return '任何能联系到它的人都可以对话'
    if 种类=='owner':
        return '仅创建者可以对话'
    return '仅允许的用户和会话可以对话'


def 智能体文(行):
    '谁在回复：预设与服务商/模型，或者还没有'
    草稿=行['access'].get('dispatch')
    if 草稿 is None:
        return '尚无 Agent 回复'
    return f'{草稿["agentPreset"]} 使用 {草稿["provider"]}/{草稿["model"]} 回复'


def 是等待审批(问题):
    '这条问题在等别人审批，不是等用户去改应用'
    return 问题['code'] in 等待审批码


def 问题文(问题):
    '一条就绪问题的中文句。不认识的码用平台给的英文句'
    return 问题文表.get(问题['code'],问题['message'])


def 失败文(错误):
    '一次动作失败的中文摘要与细节。只有认不出的失败才带原文那句'
    if isinstance(错误,连接器异常.即时通讯连接器配置错误):
        return ('机器人设置未被接受',None)
    if isinstance(错误,连接器异常.即时通讯连接器冲突):
        return ('此应用已有机器人',None)
    if isinstance(错误,连接器异常.即时通讯连接器不存在):
        return ('此机器人已不存在',None)
    if isinstance(错误,连接器异常.即时通讯连接器不可用):
        return ('平台不可用',None)
    return ('出了点问题，请重试',str(错误))
