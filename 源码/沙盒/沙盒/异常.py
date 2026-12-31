'''沙箱失败。按调用方的处置分类。

码不在这里。SANDBOX_* 由取失败码从类型映射，供命令和 SSH 的工具边界使用。
升级的四种处置不进这张表：本仓库的升级错误原先就没有码'''
from __future__ import annotations
lazy from ...基础设施.通用工具 import 紧凑json编码

__all__=[
    '沙箱错误','沙箱不可用错误','沙箱不支持政策错误','沙箱非法根错误',
    '沙箱升级错误','沙箱升级参数非法','沙箱升级不可用','沙箱升级被拒绝','沙箱升级已取消',
    '失败码工具',
]


class 沙箱错误(Exception):
    '沙箱失败的基类'

class 沙箱不可用错误(沙箱错误):
    '请求的模式在这个宿主上没有后端，拒绝无隔离运行'
    def __init__(自身,模式:str,细节:str|None=None):
        '按模式与可选运行器细节构造。说明保持给模型和调用方看的原文'
        尾巴='' if 细节 is None else f' 运行器失败：{细节}'
        消息=(
            f'请求了沙箱模式 "{模式}"，但此宿主上没有可用的沙箱后端；'
            '拒绝在无隔离的情况下运行该命令。请安装 bubblewrap，或运行强制 Landlock 的'
            '内核（Linux），或确保 sandbox-exec 可用（macOS），或确保 ACL '
            '受限令牌运行器能够启动（Windows）——否则把消费方切换到 '
            f'danger-full-access。{尾巴}'
        )
        super().__init__(消息)

class 沙箱不支持政策错误(沙箱错误,NotImplementedError):
    '选定后端做不到这份政策'
    def __init__(自身,细节:str):
        '细节是给调用方的说明'
        super().__init__(细节)

class 沙箱非法根错误(沙箱错误,ValueError):
    '显式附加目录缺失、不是目录，或是符号链接。不能改写成调用方没点名的路径'
    def __init__(自身,路径:str,细节:str):
        '路径按 JSON 字符串写入消息，方便对上配置里的那一条'
        super().__init__(f'非法的额外可写目录 {紧凑json编码(路径)}：{细节}')

class 沙箱升级错误(沙箱错误):
    '沙箱升级没有完成'

class 沙箱升级参数非法(沙箱升级错误,ValueError):
    '权限与理由不成对、理由是空的，或目标模式并不更宽。改请求才能过'

class 沙箱升级不可用(沙箱升级错误):
    '这份组合问不到批准：没有审批服务、没有调用方，或通道不可用'

class 沙箱升级被拒绝(沙箱升级错误):
    '用户拒绝了升级。停下来说明，不要换一种方式再试'

class 沙箱升级已取消(沙箱升级错误):
    '批准请求结束时没有决定'


#这三个码原先写在类上，工具结果仍要它们。升级四类没有旧码
失败码表=(
    (沙箱不可用错误,'SANDBOX_UNAVAILABLE'),
    (沙箱不支持政策错误,'SANDBOX_UNSUPPORTED_POLICY'),
    (沙箱非法根错误,'SANDBOX_INVALID_ROOT'),
)


class 失败码工具:
    '把沙箱准备失败映射成工具结果里的稳定码'

    @staticmethod
    def 取失败码(错误:Exception)->str:
        '''把沙箱准备失败映射成工具结果里的稳定码。

        未登记的类型当场 KeyError。升级失败不在这张表里'''
        for 类型,码 in 失败码表:
            if isinstance(错误,类型):
                return 码
        raise KeyError('没有登记边界码的沙箱失败类型：'+type(错误).__name__)
