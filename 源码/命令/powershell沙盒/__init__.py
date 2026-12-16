'在本地 PowerShell 外面套沙箱'
from ..命令 import 以沙箱执行,盖进程沙箱事实
from ..本地powershell import 本地PowerShell执行器

__all__=['沙盒PowerShell执行器']

class 沙盒PowerShell执行器(本地PowerShell执行器):
    '登记为 shell，依赖 sandbox 与 sandboxPolicy。基类写明类名，避免零参 super() 比到上下文壳'
    依赖=['subprocess','sandbox','sandboxPolicy']

    def __init__(自身,上下文,配置):
        '记下部署默认模式，供工具层广告'
        super().__init__(上下文,配置)
        自身.模式=上下文.sandboxPolicy.defaultMode
        自身.进程事实={}

    @property
    def 沙箱模式(自身):
        '配置的默认模式'
        return 自身.模式

    def 解析(自身,请求):
        '盖上按次政策。工具没给就用部署政策'
        规格=本地PowerShell执行器.解析(自身,请求)
        if 'sandboxPolicy' in 请求 and 请求['sandboxPolicy'] is not None:
            规格.沙箱政策=请求['sandboxPolicy']
        else:
            规格.沙箱政策=自身.ctx.sandboxPolicy.解析()
        return 规格

    def 隔离参数表(自身,规格,政策,信号=None):
        '包装本次 pwsh argv'
        return 自身.ctx.sandbox.隔离(自身.参数表(规格),政策,信号)

    def 执行(自身,规格):
        '隔离后派生。全放开仍盖沙箱事实'
        def 无沙箱执行(本次规格):
            '不套隔离的那一次派生'
            return 本地PowerShell执行器.执行(自身,本次规格)
        return 以沙箱执行(自身,规格,无沙箱执行)

    def 通知进程结束(自身,进程,标准误,启动失败,启动错误=None):
        '结算前盖每进程沙箱事实'
        盖进程沙箱事实(自身,进程,标准误,启动失败,启动错误)
        本地PowerShell执行器.通知进程结束(自身,进程,标准误,启动失败,启动错误)

default=沙盒PowerShell执行器
