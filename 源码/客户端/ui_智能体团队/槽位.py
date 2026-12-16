'本包用到的槽名、登记标识与事实名'

__all__=[
    '槽名命令视图','槽名输入右','槽名浮层','槽名分区',
    '命令键','分区标识','模式开关标识','确认标识',
    '投影键','模型选择投影键',
    '投影变了','会话变了','对话变了','请求变了',
]

槽名命令视图='conversation.chat.commandview'#每场会话的命令回执
槽名输入右='conversation.input.right'#撰写器尾部右侧
槽名浮层='shell.overlay'#整页浮层
槽名分区='conversation.session.panel.section'#会话面板的分区名册

命令键='team'#命令视图里这条回执的键
分区标识='shared-tasks'#共享任务在分区名册里的 id，面板按它排序与拖排
模式开关标识='agent-team'#模式开关在撰写器尾部的 id
确认标识='agent-team.disable'#关闭确认在浮层里的 id

投影键='agentTeam'#宿主团队投影的键
模型选择投影键='modelSelection'#判断这一场记没记过模型请求
投影变了='session/projections-invalidated'#投影集合广播
会话变了='session/view-invalidated'#界面会话广播
对话变了='conversation/session-changed'#对话绑定广播，命令回执靠它收结局
请求变了='ui-agent-team/disable-changed'#本包关闭请求的广播
