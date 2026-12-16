'im_ 系列工具的输出模式：错误、消息、历史、成员、发送、读图与读文件'

__all__=[
    '错误模式','提及模式','消息模式','读结果模式','历史结果模式',
    '成员结果模式','发送结果模式','读图结果模式','读文件结果模式',
]

错误模式={
    'type':'object','additionalProperties':False,
    'properties':{
        'status':{'type':'string','const':'error','required':True},
        'code':{'type':'string','required':True,
            'description':'即时通讯错误码：configuration、ownership、access、unavailable、capacity、persistence 或 conflict。'},
        'message':{'type':'string','required':True},
    },
}

提及模式={
    'type':'object','additionalProperties':False,
    'properties':{
        'id':{'type':'string','required':True,'description':'这条提及寻址的平台用户 id。'},
        'name':{'type':'string','description':'平台为它显示的名字。'},
    },
}

消息模式={
    'type':'object','additionalProperties':False,
    'properties':{
        'key':{'type':'string','required':True,'description':'全局消息键（机器人|标识）。'},
        'seq':{'type':'integer','required':True,'description':'聊天内序号，显示成 #序号。'},
        'chat':{'type':'string','required':True},
        'sender':{'type':'string','required':True,'description':'发送者的显示名或平台用户 id。'},
        'senderId':{'type':'string','required':True},
        'self':{'type':'boolean','required':True},
        'time':{'type':'integer','required':True},
        'text':{'type':'string','required':True},
        'mentions':{'type':'array','items':提及模式,'required':True,
            'description':'这条消息提及的人；对机器人自己的提及不列进来。'},
        'quote':{'type':'string','description':'被引用的消息键。'},
        'thread':{'type':'string','description':'消息所属的线程。'},
        'media':{'type':'array','items':{'type':'string'},'required':True,
            'description':'消息的媒体标签，例如 [图片 #12.1]。'},
    },
}

读结果模式={
    'type':'object','additionalProperties':False,
    'properties':{'message':{'type':'object','additionalProperties':True,'required':True}},
}

历史结果模式={
    'type':'object','additionalProperties':False,
    'properties':{
        'messages':{'type':'array','items':消息模式,'required':True},
        'chat':{'type':'string','required':True},
        'total':{'type':'integer','required':True,'description':'这一页有多少条。'},
    },
}

成员结果模式={
    'type':'object','additionalProperties':False,
    'properties':{
        'chat':{'type':'string','required':True},
        'members':{'type':'array','required':True,'description':'按平台顺序排列的成员，停在配置的界上。',
            'items':{'type':'object','additionalProperties':False,'properties':{
                'id':{'type':'string','required':True,'description':'提及寻址的平台用户 id。'},
                'name':{'type':'string','description':'平台为它显示的名字。'},
                'mention':{'type':'string','required':True,
                    'description':'能点到这个人的 markdown；粘进消息里就能通知到他。'},
            }}},
        'total':{'type':'integer','required':True,'description':'这次回答里有多少人。'},
        'more':{'type':'boolean','required':True,'description':'聊天是否还列着更多人。'},
    },
}

发送结果模式={
    'type':'object','additionalProperties':False,
    'properties':{
        'status':{'type':'string','enum':['confirmed','failed','uncertain','partial'],'required':True},
        'message':{'type':'string','description':'已发布消息在存储里的键。'},
        'seq':{'type':'integer','description':'已发布消息的聊天内序号。'},
        'report':{'type':'string','description':'一行说明平台没能原生渲染的部分。'},
        'error':{'type':'string','description':'发布为什么失败、是部分成功还是结果不明。'},
    },
}

读图结果模式={
    'type':'object','additionalProperties':False,
    'properties':{
        'id':{'type':'string','required':True},
        'chat':{'type':'string','required':True},
        'image':{'type':'object','additionalProperties':True,
            'description':'附件引用；渲染时解出图片块。'},
        'skipped':{'type':'string','description':'这个媒体元素为什么没有当成图片准入。'},
    },
}

读文件结果模式={
    'type':'object','additionalProperties':False,
    'properties':{
        'id':{'type':'string','required':True},
        'chat':{'type':'string','required':True},
        'file':{'type':'object','additionalProperties':False,'properties':{
            'name':{'type':'string','required':True,'description':'存下那份拷贝的显示名。'},
            'bytes':{'type':'integer','required':True,'description':'存下那份拷贝的确切字节数。'},
            'attachmentId':{'type':'string','required':True,'description':'存下那份拷贝的内容摘要。'},
        }},
        'path':{'type':'string','description':'保存进工作区的那份拷贝的路径；用你的文件工具读它。'},
        'skipped':{'type':'string','description':'这个媒体元素为什么没有当成文件准入。'},
    },
}
