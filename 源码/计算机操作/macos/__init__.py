'macOS 原生计算机操作提供方。先准备原生组件，再交给共享执行器登记工具'
from __future__ import annotations
lazy import os,platform,sys
lazy from typing import TYPE_CHECKING as 仅类型检查
lazy from . import 共享原生,原生构建,指引
lazy from ..cua import 计算机操作后端,计算机操作配置,安装计算机操作
lazy from .原生构建 import 本机原生架构,准备原生可执行文件
lazy from .共享原生 import 创建共享原生通道
lazy from .指引 import 指引
if 仅类型检查:
    from ...依赖.cordis import 上下文

__all__=['计算机操作_macos插件','说明']

class 计算机操作_macos插件:
    '辅助路径必须是绝对路径。未给出时按本机架构准备包内可执行文件'
    依赖=['computerUse','tools','systemPrompt','subprocess','agents']
    可选依赖=['ptcRuntime','settings']#提示读程序格式；长期授权取设置写入器，缺了只是不能长期保存
    Config=计算机操作配置

    def __init__(自身,上下文:上下文,配置值:计算机操作配置):
        '记下上下文与已校验的配置'
        自身.上下文=上下文
        自身.配置值=配置值

    def 初始化(自身):
        '有绝对 helperPath 就直接登记，否则按本机架构准备包内可执行文件'
        上下文=自身.上下文
        配置=自身.配置值
        if 配置.辅助路径 is not None:
            if not os.path.isabs(配置.辅助路径):
                raise RuntimeError('dsh-cua 的 helperPath 必须是绝对路径')
            安装计算机操作(上下文,配置,计算机操作后端(配置.辅助路径,创建共享原生通道,指引,说明))
            return
        机器=os.uname().machine if hasattr(os,'uname') else platform.machine()
        机器=机器.lower()
        if 机器 in ('arm64','aarch64'):
            架构名='arm64'
        elif 机器 in ('x86_64','amd64','x64'):
            架构名='x64'
        else:
            架构名=机器
        架构=本机原生架构(sys.platform,架构名)
        包根=os.path.dirname(os.path.abspath(__file__))
        辅助路径=准备原生可执行文件({
            'packageRoot':包根,
            'architecture':架构,
            'subprocess':上下文.subprocess,
            'timeoutMs':配置.构建超时毫秒,
            'graceMs':配置.宽限毫秒,
        })
        安装计算机操作(上下文,配置,计算机操作后端(辅助路径,创建共享原生通道,指引,说明))

说明='检查 macOS 权限，选择应用程序和窗口，读取 AX 状态，截取截图或派发输入。使用 getApp 返回的 appHandle；通过读取新状态核实动作。'

default=计算机操作_macos插件