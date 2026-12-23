'Windows 原生计算机操作提供方。先准备辅助程序，再交给共享执行器登记工具'
from __future__ import annotations
import os,platform
from collections.abc import Callable as 可调用
from typing import TYPE_CHECKING as 仅类型检查
from ...依赖.工具 import 未传参
from ..cua import 计算机操作后端,计算机操作配置,安装计算机操作
from .原生构建 import 本机原生架构,准备原生可执行文件
from .原生运行时 import 视窗原生运行时
from .宿主 import 视窗宿主,准备视窗子系统,留存视窗辅助
from .指引 import 指引
from ...工具.超时 import 定时器延迟上限毫秒
if 仅类型检查:
    from ...依赖.cordis import 上下文
    from ..cua import 原生运行配置
__all__=['计算机操作_windows插件','说明','视窗配置']

说明='检查 Windows 权限，选择应用程序和窗口，读取 UI Automation 树或截取截图。使用 listApps 的 AUMID。模拟的鼠标和键盘输入还不完整。'

def 节点架构()->str:
    '把 Python 的机器名收成 arm64 或 x64'
    机器=platform.machine().lower()
    if 机器 in ('arm64','aarch64'):
        return 'arm64'
    if 机器 in ('x86_64','amd64','x64'):
        return 'x64'
    return 机器

class 视窗配置(计算机操作配置):
    '共享限额之外，多 PowerShell 路径和轮询间隔'

    @classmethod
    def 校验数据(类,数据:object=未传参)->计算机操作配置:
        '连接超时缺省 30 秒。文本事件间隔缺省 0，与 macOS 的 0.25 不同'
        if 数据 is 未传参 or 数据 is None:
            数据={}
        if not isinstance(数据,dict):
            raise ValueError('CUA 配置必须是对象')
        副本=dict(数据)
        if 'connectTimeoutMs' not in 副本 or 副本['connectTimeoutMs'] is None:
            副本['connectTimeoutMs']=30000
        if 'textEventIntervalMs' not in 副本 or 副本['textEventIntervalMs'] is None:
            副本['textEventIntervalMs']=0
        基础=计算机操作配置.校验数据(副本)
        路径=副本['windowsPowerShellPath'] if 'windowsPowerShellPath' in 副本 and 副本['windowsPowerShellPath'] is not None else 'powershell.exe'
        if not isinstance(路径,str) or len(路径)<1:
            raise ValueError('windowsPowerShellPath 必须是非空字符串')
        间隔=副本['pollIntervalMs'] if 'pollIntervalMs' in 副本 and 副本['pollIntervalMs'] is not None else 25
        if type(间隔) is not int or 间隔<1 or 间隔>定时器延迟上限毫秒:
            raise ValueError(f'pollIntervalMs 必须是 1 到 {定时器延迟上限毫秒} 的整数')
        基础.powershell路径=路径
        基础.轮询间隔毫秒=间隔
        return 基础

class 计算机操作_windows插件:
    '辅助路径必须是绝对路径。未给出时按本机架构准备包内可执行文件'
    依赖=['computerUse','tools','systemPrompt','subprocess','agents']
    可选依赖=['ptcRuntime','settings']#提示读程序格式；长期授权取设置写入器，缺了只是不能长期保存
    Config=视窗配置

    def __init__(自身,上下文:上下文,配置值:视窗配置|None=None):
        '记下上下文与原始配置'
        自身.上下文=上下文
        自身.配置值=配置值

    def 初始化(自身):
        '按宿主准备辅助程序，再交给共享执行器'
        # 先确认宿主；helperPath 写出时必须已是绝对路径
        上下文=自身.上下文
        配置值=自身.配置值
        宿主种类=视窗宿主()
        if 配置值.辅助路径 is not None and not os.path.isabs(配置值.辅助路径):
            raise RuntimeError('Windows CUA 的 helperPath 必须是绝对路径')
        视窗=None
        # WSL 用 Windows 侧架构并留下缓存副本；本机则按包内架构准备
        if 宿主种类=='wsl':
            视窗=准备视窗子系统({
                'subprocess':上下文.subprocess,
                'timeoutMs':配置值.连接超时毫秒,
                'graceMs':配置值.宽限毫秒,
                'powershellPath':配置值.powershell路径,
            })
            架构=视窗['architecture']
        else:
            架构=本机原生架构('win32',节点架构())
        辅助路径=配置值.辅助路径
        if 辅助路径 is None:
            包根=os.path.dirname(os.path.abspath(__file__))
            辅助路径=准备原生可执行文件({
                'packageRoot':包根,
                'architecture':架构,
                'subprocess':上下文.subprocess,
                'timeoutMs':配置值.构建超时毫秒,
                'graceMs':配置值.宽限毫秒,
            })
        if 视窗 is not None:
            辅助路径=留存视窗辅助(辅助路径,视窗['cacheDirectory'])
        # 运行时随提供方拆除；WSL 走标准流，本机走管道
        运行时=视窗原生运行时(上下文,配置值.轮询间隔毫秒,1000,'stdio' if 宿主种类=='wsl' else 'pipe')

        def 挂拆除()->可调用:
            '提供方拆除时等辅助进程退出'
            def 拆除():
                '释放共享进程'
                运行时.释放()
            return 拆除

        上下文.副作用(挂拆除,'cua-windows.native-runtime')

        def 创建通道(所有者:上下文,原生配置:原生运行配置)->object:
            '智能体一条管道'
            return 运行时.连接(所有者,原生配置)

        安装计算机操作(上下文,配置值,计算机操作后端(辅助路径,创建通道,指引,说明))

default=计算机操作_windows插件
