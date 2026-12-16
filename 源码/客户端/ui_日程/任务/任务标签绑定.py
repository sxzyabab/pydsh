'刷新后按会话和页标识找回上次打开的任务。记忆留在这一份实例上'
__all__=['任务标签绑定']

class 任务标签绑定:
    '进程内的任务页绑定。活动页标识用来在写入时丢掉已经关掉的页'
    def __init__(自身,活动页标识=None):
        '记下活动页查询与这一窗口的记忆'
        自身.活动页标识=活动页标识
        自身.记忆={}

    def 读取(自身,会话标识,页):
        '种类或内容标识对不上就当没有'
        条目=自身.记忆.get(会话标识,{}).get(页['id'])
        if 条目 is None:
            return None
        if 条目['kind']!=页['kind'] or 条目['contentId']!=页['contentId']:
            return None
        return {'sessionId':条目['sessionId'],'id':条目['id']}

    def 丢掉不配(自身,会话标识,页):
        '读完之后再删种类对不上的条目'
        条目=自身.记忆.get(会话标识,{}).get(页['id'])
        if 条目 is None:
            return
        if 条目['kind']==页['kind'] and 条目['contentId']==页['contentId']:
            return
        自身.忘记(会话标识,页)

    def 写入(自身,会话标识,页,目标):
        '记下这一页正在看的任务'
        条目=dict(自身.记忆.get(会话标识,{}))
        条目[页['id']]={'kind':页['kind'],'contentId':页['contentId'],'sessionId':目标['sessionId'],'id':目标['id']}
        自身.落定(会话标识,条目)

    def 忘记(自身,会话标识,页):
        '任务已经不在，删掉这一页的条目'
        条目=dict(自身.记忆.get(会话标识,{}))
        if 页['id'] in 条目:
            del 条目[页['id']]
        自身.落定(会话标识,条目)

    def 清空(自身):
        '放下这一窗口的缓存'
        自身.记忆={}

    def 落定(自身,会话标识,条目):
        '非空的活动页名单会丢掉已经关掉的页。空文档整格删掉'
        活动=None
        if 自身.活动页标识 is not None:
            活动=自身.活动页标识(会话标识)
        if 活动 is None or len(活动)==0:
            留下=条目
        else:
            留下={}
            for 页标识,值 in 条目.items():
                if 页标识 in 活动:
                    留下[页标识]=值
        if len(留下)==0:
            自身.记忆.pop(会话标识,None)
        else:
            自身.记忆[会话标识]=留下
