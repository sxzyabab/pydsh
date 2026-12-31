'本进程里的隧道工人线程。命令在它就绪之前先排队'
from __future__ import annotations
lazy from typing import TYPE_CHECKING as 仅类型检查
lazy import queue
if 仅类型检查:
    from ....依赖.cordis import 上下文
lazy import threading
lazy import uuid
lazy from ...宿主网关.工人 import 跑网关工人
__all__=['隧道工人','工人命令']

def 工人命令()->dict:
    '这个构建在线程里跑工人，不另起解释器'
    return {'executable':'thread','args':()}

class 隧道工人:
    '一份登记带一个令牌。工人线程退出之后，已登记的分享会交给下一次开始'
    def __init__(自身,上下文:上下文,选项:dict|None=None):
        '队列空着，事件走 context 广播'
        自身.上下文=上下文
        自身.队列=queue.Queue()
        自身.请求={}
        自身.登记={}
        自身.线程=None
        自身.停止中=False

    def 开始(自身):
        '已经在跑就不再起一条'
        if 自身.停止中 or 自身.线程 is not None:
            return
        def 发送(事件:dict):
            if 事件.get('type')=='share-rpc-request':
                自身.请求[事件['token']]=事件
            自身.上下文.广播('liveshare/gateway-event',事件)
        def 取出命令()->object:
            return 自身.队列.get()
        def 跑():
            '把命令解释器跑在这条线程上'
            跑网关工人(发送,取出命令)
        自身.线程=threading.Thread(target=跑,daemon=True)
        自身.线程.start()

    def 发送(自身,命令:dict):
        'add-share 在这里签发注册令牌。停了就丢掉'
        if 自身.停止中:
            return
        if 命令.get('type')=='share-rpc-response':
            请求=自身.请求.get(命令.get('token'))
            if 请求 is None or 请求['id']!=命令.get('id') or 请求['shareId']!=命令.get('shareId'):
                return
            登记=自身.登记.get(请求['shareId'])
            if 登记 is None or 登记['registrationToken']!=请求['registrationToken']:
                return
            自身.请求.pop(命令['token'],None)
            送出=dict(命令)
            送出['registrationToken']=请求['registrationToken']
            自身.队列.put(送出)
            return
        送出=dict(命令)
        if 命令.get('type')=='add-share':
            令牌=str(uuid.uuid4())
            送出['registrationToken']=令牌
            自身.登记[命令['share']['shareId']]={'spec':命令['share'],'registrationToken':令牌,'connected':False}
        if 命令.get('type')=='remove-share':
            自身.登记.pop(命令.get('shareId'),None)
        if 自身.线程 is None:
            自身.开始()
        自身.队列.put(送出)

    def 停止(自身):
        '通知工人关掉全部分享，并等到线程结束'
        自身.停止中=True
        自身.登记.clear()
        if 自身.线程 is None:
            return
        自身.队列.put({'type':'shutdown'})
        自身.队列.put(None)
        自身.线程.join(timeout=3)
        自身.线程=None
