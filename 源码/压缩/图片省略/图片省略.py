__all__=['省略最旧图片']

def 省略最旧图片(会话,源事件序号表,张数):
    """记下一次省略最旧保留输入图片出现的决定。
    助手节点排除。
    返回是否还有可省略出现"""
    目标表=[]
    剩余=张数
    for 序号 in 源事件序号表:
        if 剩余==0:
            break
        事件=会话.events[序号]
        类型=事件['type']
        if 类型!='user/message' and 类型!='tool/result':
            continue
        消息=会话.派生事件消息(事件)
        图片下标表=[]
        图片下标=0
        def 访问(块列表):
            '在块树里选出未省略图片'
            nonlocal 剩余,图片下标
            for 块 in 块列表:
                if 剩余==0:
                    break
                if 块['type']=='image':
                    if 'offloaded' not in 块 or 块['offloaded'] is not True:
                        图片下标表.append(图片下标)
                        剩余-=1
                    图片下标+=1
        访问(消息['content'])
        if len(图片下标表)>0:
            目标表.append({'seq':序号,'imageIndexes':图片下标表})
    if len(目标表)==0:
        return False
    会话.追加('image/offload',{'targets':目标表})
    return True
