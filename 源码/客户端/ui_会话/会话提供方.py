def 渲染会话区域(会话标识,属性):
    '没有会话标识时调用空分支，有时返回调用方给的子树'
    if 会话标识 is None:
        空=None
        if 'empty' in 属性:
            空=属性['empty']
        if 空 is None:
            return None
        结果=空()
        if 结果 is None:
            return None
        return 结果
    return 属性['children']
