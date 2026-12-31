'''由已配置的 DeepSeek 凭证派生的可用性，全程不联系任何服务。
探测是同步的：刷新返回时最新状态已经发布。
'''
from __future__ import annotations
lazy import threading
lazy from collections.abc import Callable as 可调用
lazy from ...账号.deepseek鉴权 import 鉴权错误
lazy from ...凭据.本地凭据 import 本地凭据错误
lazy from ..文本转语音 import 不可用原因
lazy from ..文本转语音.类型 import 可用性状态

__all__=['凭据可用性']

class 凭据可用性:
    '一份凭证探测结果，作为提供方登记的 availability 来源'
    def __init__(自身,检查:可调用):
        '检查是同步的凭证探测，返回可用性 dict'
        自身.检查=检查
        自身.当前=可用性状态('unavailable',原因=不可用原因)
        自身.监听者=set()
        自身.已停止=False
        自身.锁=threading.Lock()

    def 快照(自身)->可用性状态:
        '最近一次发布的可用性'
        return 自身.当前

    def 订阅(自身,监听:可调用)->可调用:
        '登记失效通知，交出退订函数'
        自身.监听者.add(监听)
        def 退订():
            '去掉这条订阅'
            自身.监听者.discard(监听)
        return 退订

    def 刷新(自身):
        '探测一次再发布；凭证读取的失败记成 failed，其余异常是真缺陷'
        try:
            下一份=自身.检查()
        except (鉴权错误,本地凭据错误) as 错误:
            #凭证探测只可能抛这两类：账号鉴权失败与本地凭证存储不可用
            下一份=可用性状态('failed',消息=str(错误))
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
