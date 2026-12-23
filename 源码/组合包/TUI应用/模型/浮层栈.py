'''浮层栈。模态栈，同时只有一个浮层持有焦点。栈本身只管进出'''
from __future__ import annotations
__all__=['浮层协议','浮层栈']

class 浮层协议:
    '浮层必须提供 名、标题、要关、处理(键) 与 画(画布, 区域)'
    def __init__(自身,名:str,标题:str):
        '记下名称与标题'
        自身.名=名
        自身.标题=标题
        自身.要关=False

    def 关闭(自身):
        '请求关闭'
        自身.要关=True

    def 处理(自身,键:object)->object:
        '子类实现；交回 关闭 或 继续'
        raise NotImplementedError('浮层.处理')

    def 画(自身,画布:object,区域:object):
        '子类实现；自己决定多大、画在哪里'
        raise NotImplementedError('浮层.画')

class 浮层栈:
    '模态栈。同时只有一个浮层持有焦点'
    def __init__(自身):
        '空栈'
        自身.列表=[]

    def 当前(自身)->object:
        '栈顶浮层；空栈交回 None'
        return 自身.列表[-1] if len(自身.列表)>0 else None

    def 推入(自身,层:object):
        '压入一个浮层'
        自身.列表.append(层)

    def 处理(自身,键:object)->bool:
        '把按键交给栈顶，处理完按需弹出'
        层=自身.当前()
        if 层 is None:
            return False
        层.处理(键)
        if 层.要关:
            for 序号 in range(len(自身.列表)-1,-1,-1):
                if 自身.列表[序号] is 层:
                    自身.列表.pop(序号)
                    break
            return True
        return False

    def 空(自身)->bool:
        '是否没有浮层'
        return len(自身.列表)==0
