'''由已配置的 DeepSeek 凭证派生的准备状态，全程不联系任何服务。
探测是同步的：刷新返回时最新状态已经发布。
'''
from __future__ import annotations
lazy from collections.abc import Callable as 可调用
lazy import threading
lazy from ...账号.deepseek鉴权 import 鉴权错误
lazy from ...凭据.本地凭据 import 本地凭据错误
lazy from ..语音转写.类型 import 准备状态

__all__=['不可用原因','凭据可用性']

不可用原因='sign-in-required'#客户端据此提示先登录，与上游 SpeechUnavailableReason 同值

class 凭据可用性:
    '一份凭证探测结果，作为提供方登记的 preparation 来源'
    def __init__(自身,检查:可调用):
        '检查是同步的凭证探测，返回准备状态 dict'
        自身.检查=检查
        自身.当前=准备状态('unavailable',原因=不可用原因)
        自身.监听者=set()
        自身.已停止=False
        自身.锁=threading.Lock()

    def 快照(自身)->准备状态:
        '最近一次发布的准备状态'
        return 自身.当前

    def 订阅(自身,监听:可调用)->可调用:
        '登记失效通知，交出退订函数'
        自身.监听者.add(监听)
        def 退订():
            '去掉这条订阅'
            自身.监听者.discard(监听)
        return 退订

    def 准备(自身,选项:dict|None=None):
        '云端识别没有可下载的资源，重新探测一次就是全部准备'
        自身.刷新()

    def 取消(自身):
        '探测在调用线程里同步跑完，没有可取消的准备工作'
        return None

    def 刷新(自身):
        '探测一次再发布；凭证读取的失败记成 failed，其余异常是真缺陷'
        try:
            下一份=自身.检查()
        except (鉴权错误,本地凭据错误) as 错误:
            #凭证探测只可能抛这两类：账号鉴权失败与本地凭证存储不可用
            下一份=准备状态('failed',消息=str(错误))
        with 自身.锁:
            if 自身.已停止:
                return None
            自身.当前=下一份
            待通知=list(自身.监听者)
        for 监听 in 待通知:
            监听()
        return None

    def 停止(自身):
        '停止发布并清空订阅'
        with 自身.锁:
            自身.已停止=True
            自身.监听者.clear()
