'Windows ACL 沙箱的失败。Win32 码是系统调用返回的数字，不是路由用的字符串'
from __future__ import annotations

class 访问控制错误(Exception):
    'Windows ACL 沙箱的校验与编排错误'

class Win32错误(访问控制错误,OSError):
    '失败即关闭的 Win32 错误，携带 API 名与精确 Win32 码'
    def __init__(自身,接口名:str,win32码:int,细节:str|None=None):
        '按 API 名、Win32 码与可选细节构造'
        消息=接口名+' failed (Win32 '+str(win32码)+')'
        if 细节 is not None:
            消息=消息+': '+细节
        super().__init__(消息)
        自身.api=接口名
        自身.win32Code=win32码

class 运行器失败(访问控制错误):
    '已向 stderr 打印签名行的运行器失败'
