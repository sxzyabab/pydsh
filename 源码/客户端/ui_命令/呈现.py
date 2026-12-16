from ..ui_基础界面组件 import 图标下载16,图标列表笔16,图标目标16

__all__=['分区行名','宿主面']

分区行名={
    'add':('file','goal','plan','feedback'),
    'commands':('compact','permission','model','export'),
}

宿主面={
    'goal':{
        'label':'目标',
        'description':'设置或查看长期任务目标',
        'token':'目标',
        'icon':图标目标16,
    },
    'plan':{
        'label':'计划',
        'description':'进入或退出计划模式',
        'token':'计划',
        'icon':图标列表笔16,
    },
    'feedback':{
        'label':'反馈',
        'description':'发送关于当前会话的反馈',
        'token':'反馈',
        'icon':None,
    },
    'compact':{
        'label':'压缩',
        'description':'压缩以上对话内容',
        'token':'压缩',
        'icon':None,
    },
    'permission':{
        'label':'权限',
        'description':'切换权限预设（沙箱模式与审批策略）',
        'token':'权限',
        'icon':None,
    },
    'export':{
        'label':'下载日志',
        'description':'将当前会话内容导出为 ZIP',
        'token':'导出',
        'icon':图标下载16,
    },
}
