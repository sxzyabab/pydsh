from __future__ import annotations
lazy from typing import TYPE_CHECKING as 仅类型检查
lazy from ...沙盒.沙盒 import 沙箱提供方,隔离结果,运行器失败规则
lazy from ...沙盒.沙盒 import 沙箱不可用错误
lazy from ..ssh import ssh错误,远程操作错误
lazy from . import 异常
lazy from .异常 import ssh沙盒错误
if 仅类型检查:
    from ...沙盒.沙盒策略 import 沙箱政策

__all__=['ssh沙盒错误','ssh沙盒提供方']

def 事实模式(待验:object)->dict:
    'argv/enforcement/denialSignatures/runnerFailureRules'
    if not isinstance(待验,dict):
        raise ssh沙盒错误('需要沙箱事实对象')
    if 'argv' not in 待验 or not isinstance(待验['argv'],list) or len(待验['argv'])<1:
        raise ssh沙盒错误('需要已隔离的 argv')
    if 待验.get('enforcement') not in ('full','partial'):
        raise ssh沙盒错误('需要 enforcement')
    return 待验

class ssh沙盒提供方(沙箱提供方):
    '在同一主机解析隔离请求'
    依赖=['ssh']
    def 隔离(自身,参数表:list,政策:沙箱政策,信号:object=None)->隔离结果:
        """把 argv 与政策交给辅助程序。
        调用线程等到远端应答。成功返回规范化后的隔离结果；远端失败抛出沙箱不可用错误。
        """
        def 整理(隔离事实:dict)->隔离结果:
            '远端应答到手后收成隔离结果'
            规则表=[]
            for 规则 in 隔离事实['runnerFailureRules']:
                允许=tuple(规则['allowedExitCodes']) if 'allowedExitCodes' in 规则 else None
                说明=tuple(规则['informationalLines']) if 'informationalLines' in 规则 else None
                规则表.append(运行器失败规则(tuple(规则['fatalSignatures']),允许,说明))
            拒绝=tuple(隔离事实['denialSignatures']) if 'denialSignatures' in 隔离事实 else ()
            return 隔离结果(tuple(隔离事实['argv']),隔离事实['enforcement'],拒绝,tuple(规则表))
        def 转换错误(错误:object):
            '远端失败提升为沙箱不可用错误，别的错误原样抛出'
            if isinstance(错误,(远程操作错误,ssh错误)):
                raise 沙箱不可用错误(政策.模式,str(错误))
            raise 错误
        try:
            隔离事实=自身.所属上下文.ssh.请求('sandbox',{'argv':list(参数表),'policy':政策},事实模式)
            return 整理(隔离事实)
        except Exception as 错误:
            转换错误(错误)

default=ssh沙盒提供方
