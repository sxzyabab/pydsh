'Notion 插件页固定中文文案'

__all__=['账号文案']

账号文案={
    'title':'Notion 账号',
    'connect':'连接 Notion',
    'activation':{
        'title':'连接 Notion 账号',
        'body':'Notion 插件已开启。连接你的 Notion 账号后，就可以在对话中使用它。',
    },
    'detail':{
        'disconnected':'连接 Notion 账号后，可以在对话中搜索、读取和编辑你授权的页面与数据库。',
        'waitingBrowser':'已打开 Notion 授权页面。在 Notion 中确认后，回到这里查看结果。',
        'authorizing':'正在与 Notion 完成授权。',
        'connecting':'正在连接 Notion。',
        'connected':'可以在对话中直接请 Agent 使用 Notion。',
        'rejected':'Notion 不再接受当前授权，请重新连接。',
        'scope':'当前授权缺少所需权限。重新连接时，请在 Notion 中确认权限。',
    },
    'signOut':{
        'title':'退出 Notion 登录？',
        'body':'将删除 DSH 保存的 Notion 授权，之后对话中无法使用 Notion。如需在 Notion 一侧撤销连接，请到 Notion 的设置中处理。',
    },
    'notice':{
        'connected':'Notion 已连接',
        'signedOut':'已退出 Notion 登录',
    },
}
