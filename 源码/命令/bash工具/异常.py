'''bash 工具在执行出口的失败。

参数问题默认记 ToolArgsError，消息保持抛出处原文。
沙箱领域失败没有码，离开执行函数时从类型映射成已经落盘的 name 与 code。
升级四类不在沙盒的取失败码里，本文件单独对上 SANDBOX_ESCALATION_*。'''
from __future__ import annotations
lazy from ...模型后端.llm import harness错误
lazy from ...沙盒.沙盒 import (
    沙箱不可用错误,
    沙箱不支持政策错误,
    沙箱非法根错误,
    沙箱升级错误,
    沙箱升级参数非法,
    沙箱升级不可用,
    沙箱升级被拒绝,
    沙箱升级已取消,
    失败码工具,
)

__all__=['命令工具错误','沙箱失败工具','沙箱失败类型']

#沙箱错误基类没有从沙盒包根导出。这四类盖住会冒到工具边界的失败
沙箱失败类型=(沙箱不可用错误,沙箱不支持政策错误,沙箱非法根错误,沙箱升级错误)

#子类写在父类前面。升级不进沙盒的取失败码
_升级码表=(
    (沙箱升级参数非法,'SANDBOX_ESCALATION_INVALID_ARGUMENT'),
    (沙箱升级不可用,'SANDBOX_ESCALATION_UNAVAILABLE'),
    (沙箱升级被拒绝,'SANDBOX_ESCALATION_REJECTED'),
    (沙箱升级已取消,'SANDBOX_ESCALATION_CANCELLED'),
)
_沙箱名字表=(
    (沙箱不可用错误,'SandboxUnavailableError'),
    (沙箱不支持政策错误,'SandboxUnsupportedPolicyError'),
    (沙箱非法根错误,'SandboxInvalidRootError'),
)


class 命令工具错误(harness错误):
    'bash 失败在工具结果上的投影，保留 name 与 code'
    def __init__(自身,消息:str,码:str='INVALID_ARGS',名字:str='ToolArgsError'):
        '参数问题用默认码。缺服务和任务没有进程由调用处传入别的码'
        super().__init__(消息,码)
        自身.name=名字

class 沙箱失败工具:
    '执行函数出口：沙箱失败换成工具结果能记下的框架错误'

    @staticmethod
    def 收成沙箱失败(错误:Exception):
        '''执行函数出口：沙箱失败换成工具结果能记下的框架错误。

        未登记的类型当场 KeyError。沙箱错误是领域基类，不直接对应一个码'''
        if isinstance(错误,沙箱升级错误):
            for 类型,码 in _升级码表:
                if isinstance(错误,类型):
                    raise 命令工具错误(str(错误),码,'SandboxEscalationError') from 错误
            raise KeyError('没有登记工具边界的沙箱升级类型：'+type(错误).__name__)
        for 类型,名字 in _沙箱名字表:
            if isinstance(错误,类型):
                raise 命令工具错误(str(错误),失败码工具.取失败码(错误),名字) from 错误
        raise KeyError('没有登记工具边界的沙箱失败类型：'+type(错误).__name__)
