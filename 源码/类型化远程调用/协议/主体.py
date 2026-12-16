'读取当前远程调用的非所有者调用者'

def 主体于(调用):
    '调用外和所有者都返回空。调用是网关调用对象，对等端与主体是字典'
    if 调用 is None:
        return None
    对等=调用.peer
    if 对等 is None or 'principal' not in 对等:
        return None
    主体=对等['principal']
    if 主体 is None or 主体.get('kind')=='owner':
        return None
    return 主体
