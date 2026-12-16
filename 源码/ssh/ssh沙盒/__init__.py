from ...沙盒.沙盒 import 沙箱提供方
from ...沙盒.沙盒 import 沙箱不可用错误
from ..ssh import ssh错误,远程操作错误
from .异常 import ssh沙盒错误

__all__=['ssh沙盒错误','ssh沙盒提供方']

def 事实模式(待验):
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
    def 隔离(自身,参数表,政策,信号=None):
        """把 argv 与政策交给辅助程序。
        调用线程等到远端应答。成功返回规范化后的隔离结果；远端失败抛出沙箱不可用错误。
        """
        def 整理(隔离事实):
            '远端应答到手后规范化规则'
            规则表=[]
            for 规则 in 隔离事实['runnerFailureRules']:
                规则项={'fatalSignatures':规则['fatalSignatures']}
                if 'allowedExitCodes' in 规则:
                    规则项['allowedExitCodes']=规则['allowedExitCodes']
                if 'informationalLines' in 规则:
                    规则项['informationalLines']=规则['informationalLines']
                规则表.append(规则项)
            结果=dict(隔离事实)
            结果['runnerFailureRules']=规则表
            return 结果
        def 转换错误(错误):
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
