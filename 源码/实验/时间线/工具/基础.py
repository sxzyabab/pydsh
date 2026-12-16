'计划、阅读和回复讨论。用户自己的编辑不从这些工具进去'


def _登记(上下文,工具):
    '副作用体返回工具登记的拆除器'
    def 挂上():
        '登记并在卸下时摘掉'
        return 上下文.tools.登记(工具)
    return 挂上


def _文本输出():
    '普通工具结果只有一段 content'
    return {
        'type':'object',
        'additionalProperties':False,
        'properties':{'content':{'type':'string','required':True}},
    }


def _任务输出():
    '任务工具额外带一份给卡片的回执'
    return {
        'type':'object',
        'additionalProperties':False,
        'properties':{
            'content':{'type':'string','required':True},
            'receipt':{'type':'json','required':True},
        },
    }
