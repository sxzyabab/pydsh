from __future__ import annotations
lazy from ..异常 import 对话错误

__all__=[#仅中文公开名
    '撰写附件','英雄智能体预设属主','会话体属主','页眉动作属主',
    '输入区','视图属主','聊天文件提及','回合尾属主','助手动作属主','聊天节点属主',
    '详情工具属主','命令行属主','会话根注入','会话体注入','会话页眉注入',
    '撰写栏属主','撰写栏注入','输入控件属主','撰写链属主','聊天滚动位置','聊天视图注入',
    '详情注入','空白工作区属主','审批等待','待决审批','会话根子槽','会话内容子槽','会话内容本地席',
    '聊天节点回合注入',
    '槽名主会话','槽名会话','槽名会话体','槽名页眉','槽名视图','槽名聊天节点','槽名命令视图',
    '槽名回合尾','槽名助手动作','槽名详情工具','槽名撰写链','槽名撰写栏','槽名输入停靠',
    '槽名撰写停靠','槽名输入左','槽名输入右','槽名计划','槽名权限','槽名模型','槽名英雄工作区',
    '槽名英雄预设','槽名输入叠层','槽名详情','对话错误',
]

槽名主会话='main.conversation'#主面板会话壳
槽名会话='conversation'#历史根别名（文档/旧登记）
槽名会话体='conversation.session'#严格会话体
槽名页眉='conversation.session.header'
槽名视图='conversation.view'#视图环
槽名聊天节点='conversation.chat.node'#键控节点
槽名命令视图='conversation.chat.commandview'
槽名回合尾='conversation.chat.turnTail'
槽名助手动作='conversation.chat.assistant-actions'
槽名详情工具='conversation.details.tool'
槽名撰写链='conversation.composer'#撰写接管链
槽名撰写栏='conversation.composer.bar'#默认栏
槽名输入停靠='conversation.input.dock'#卡片上方停靠
槽名撰写停靠='conversation.composer.dock'#卡片下方停靠
槽名输入左='conversation.input.left'
槽名输入右='conversation.input.right'
槽名计划='conversation.input.plan'
槽名权限='conversation.input.permission'
槽名模型='conversation.input.model'
槽名英雄工作区='conversation.hero.workspace'
槽名英雄预设='conversation.hero.agentPreset'
槽名输入叠层='conversation.input.overlay'
槽名详情='details'

会话根子槽={#主会话壳 children（仅页眉；内容走工厂）
    'conversation.session.header':{'kind':'single','scope':'session'},
}

会话内容子槽={#conversation.content 工厂 children
    'conversation.session':{'kind':'single','scope':'session'},
    'conversation.composer':{'kind':'chain','scope':'session'},
    'conversation.composer.bar':{'kind':'single','scope':'session-maybe'},
    'conversation.input.dock':{'kind':'list','scope':'session'},
    'conversation.hero.brand.mark':{'kind':'single','scope':'root'},
    'conversation.hero.workspace':{'kind':'single','scope':'root'},
    'conversation.hero.agentPreset':{'kind':'single','scope':'session-maybe'},
}

会话内容本地席={#工厂本地席
    'views':{'scope':'session'},
    'widthControls':{'scope':'root'},
}

撰写附件=dict#kind/id/file/previewUrl
英雄智能体预设属主=dict#选择钮自管，禁止 children
会话体属主=dict#可选 wrapActiveBody
页眉动作属主=dict#空份额，控件自给自足
输入区=dict#session 与 input 的瞬时快照
视图属主=dict#inspect / onInspectDone
聊天文件提及=dict#forClosing，交给回合尾属主
回合尾属主=dict#turn / seq / openFile
助手动作属主=dict#messageId
聊天节点属主=dict#selectedCallId / cwd / openFile / inspectCall / forkAt / loadImage / fileMentions
详情工具属主=dict#block / cwd
命令行属主=dict#node / compaction
会话根注入=dict#selectWorkspace 经 openWorkspace，打开前 beforeOpen 迁移草稿，再加会话服务对象
会话体注入=dict#工作区注册表 / uiSession / 输入壳
会话页眉注入=dict#视图存储 / 会话面 / open
撰写栏属主=dict#variant / blocked / disabled / workspacePickerOpen
撰写栏注入=dict#keyboard / addFiles / 提交 / 上传 / 输入壳 / 输入枢纽
输入控件属主=dict#locked
撰写链属主=dict#interactions / session
聊天滚动位置=dict#anchorKey / anchorTop / 距底偏移
聊天视图注入=dict#聊天目标 / 会话 / 对话绑定 / 投影 / 呈现 / 会话面，外加 openFile / loadOlder / loadImage / inspectCall / forkAt / fileMentions
详情注入=dict#closeDetails
空白工作区属主=dict#open / anchorRef / selectedId / onPick / onClose
审批等待=dict#PendingWait<'approval'> 形

聊天节点回合注入={#CHAT_NODE_INJECT 形状说明
    '回合数据':'取回合数据的回调',
}

class 待决审批:
    '渲染身份与问题材料透明转发；answer 拥有线上编码。载体为跨包 dict'
    def __init__(自身,等待:object):
        '记下一次待决审批的运行时载体'
        自身.等待=等待

    @property
    def key(自身)->object:
        '不透明渲染键，从载体转发'
        return 自身.等待['key']

    @property
    def toolName(自身)->object:
        '问题所涉工具，从载荷转发'
        return 自身.等待['payload']['toolName']

    @property
    def reason(自身)->object:
        '人类可读 WHY，从载荷转发'
        载荷=自身.等待['payload']
        return 载荷['reason'] if 'reason' in 载荷 else None

    @property
    def callId(自身)->object:
        '命令行查找键，从载荷转发'
        载荷=自身.等待['payload']
        return 载荷['callId'] if 'callId' in 载荷 else None

    def answer(自身,结果:object):
        '被拒绝的载体回执会抛。respond 返回任务'
        回执=自身.等待.respond({
            'ok':True,#成功路径
            'value':{
                'sessionId':自身.等待['sessionId'],
                'approvalId':自身.等待['payload']['approvalId'],
                'outcome':结果,#allowed-once / rejected
            },
        }).等待()
        if not 回执['accepted']:
            原因=回执['reason'] if 'reason' in 回执 else None
            raise 对话错误('approval response rejected: '+str(原因),原因=原因)
