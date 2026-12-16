'所有者自己的显示名。给拿不到身份状态的座位用，不写进会话日志'
import threading
from ..所有者分享 import 调用分享,读远程
from .所有者身份 import 读所有者身份
__all__=['记住所有者展示','忘记所有者展示','记住所有者身份']

当前={}


def 记住所有者展示(身份):
    '主体和显示名没变就不写'
    global 当前
    if not isinstance(身份,dict):
        return
    主体=身份.get('subjectId')
    显示名=身份.get('displayName')
    if 主体==当前.get('subjectId') and 显示名==当前.get('displayName'):
        return
    下一={}
    if 主体 is not None:
        下一['subjectId']=主体
    if 显示名 is not None:
        下一['displayName']=显示名
    当前=下一


def 忘记所有者展示():
    '本来就是空的就不改'
    global 当前
    if 当前.get('subjectId') is None and 当前.get('displayName') is None:
        return
    当前={}


def 记住所有者身份(分享):
    '读宿主报的身份。失败或不再是 verified 就忘掉旧名字'
    读取函数=None
    if isinstance(分享,dict):
        读取函数=分享.get('identity')
    else:
        读取函数=getattr(分享,'identity',None)
    if not callable(读取函数):
        return

    def 读取身份():
        '不挡住挂上分享动作的那一拍'
        try:
            结果=调用分享(分享,'identity',{})
            成功,数据,_=读远程(结果)
            if 成功 is not True:
                忘记所有者展示()
                return
            身份=读所有者身份(数据,'')
            if 身份.get('state')=='verified':
                记住所有者展示(身份)
                return
            忘记所有者展示()
        except Exception:
            忘记所有者展示()

    线程=threading.Thread(target=读取身份)
    线程.daemon=True
    线程.start()
