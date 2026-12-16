'一份回合或步骤上、按键存放的位置数据'
from ...异常 import 对话错误

__all__=['可变位置数据存储']

class 可变位置数据存储:
    '一份回合或步骤上、按键存放的位置数据'
    def __init__(自身,标脏):
        '记下把本存储标脏的回调'
        自身.标脏回调=标脏
        自身.条目={}

    def get(自身,键名):
        '读当前值'
        项=自身.条目.get(键名)
        if 项 is None:
            return None
        return 项['value']

    def remove(自身,所有者,键名):
        '只有所有者自己能删'
        当前=自身.条目.get(键名)
        if 当前 is None or 当前['owner']!=所有者:
            return False
        del 自身.条目[键名]
        自身.变更(键名)
        return True

    def set(自身,所有者,键名,取值):
        '值没变不标脏。别人已经占了这个键就失败'
        当前=自身.条目.get(键名)
        if 当前 is not None and 当前['owner']!=所有者:
            raise 对话错误('conversation Location data "'+键名+'" is already owned by '+当前['owner'])
        if 当前 is not None and 当前['value'] is 取值:
            return False
        自身.条目[键名]={'owner':所有者,'value':取值}
        自身.变更(键名)
        return True

    def replace(自身,条目表):
        '整表替换。所有者和值都没变就不标脏'
        变更键=[]
        键集=set(自身.条目.keys())
        键集.update(条目表.keys())
        for 键名 in 键集:
            当前=自身.条目.get(键名)
            下一=条目表.get(键名)
            当前所有者=None if 当前 is None else 当前['owner']
            下一所有者=None if 下一 is None else 下一['owner']
            当前值=None if 当前 is None else 当前['value']
            下一值=None if 下一 is None else 下一['value']
            if 当前所有者!=下一所有者 or 当前值 is not 下一值:
                变更键.append(键名)
        if len(变更键)==0:
            return False
        自身.条目=dict(条目表)
        for 键名 in 变更键:
            自身.变更(键名)
        return True

    def 变更(自身,键名):
        '通知外层这一份数据变了'
        自身.标脏回调(自身)
