'目录选择缝的原生后端：在宿主屏幕上打开一次系统目录框'
from __future__ import annotations
lazy import sys
lazy from typing import TYPE_CHECKING as 仅类型检查
lazy from ..目录选择器 import 目录选择器
lazy from ...工具.原生命令 import 原生命令工具
lazy from .原生选择 import 选择钩子,对话框标题,苹果面板,窗口脚本,原生选择工具
lazy from .异常 import 目录选择器原生错误
lazy from . import (
    原生选择,
    异常,
)
if 仅类型检查:
    from ...依赖.cordis import 上下文

__all__=['原生目录选择器','原生选择','异常']

class 原生能力:
    '种类为 native。同一个服务始终交出这一个对象'
    种类='native'

    def 选取(自身,信号:object,钩子:选择钩子|None=None)->str|None:
        '打开一次系统目录框，取消返回 None。钩子是选择钩子'
        if 钩子 is None or 钩子.平台 is None:
            平台=sys.platform
        else:
            平台=钩子.平台
        if 钩子 is None or 钩子.运行 is None:
            运行=原生命令工具.运行原生命令
        else:
            运行=钩子.运行
        不中止=type('不中止',(),{'aborted':False})()#宿主命令接口仍要这个对象，这里不会置位
        #macOS 用系统 JXA 打开面板
        if 平台=='darwin':
            参数=['-l','JavaScript','-e',苹果面板,对话框标题]
            结果=运行('osascript',参数,不中止)
            return 原生选择工具.输出路径(结果['stdout'])
        #Windows 用 STA 下的 FolderBrowserDialog
        if 平台=='win32':
            参数=['-NoProfile','-STA','-Command',窗口脚本]
            结果=运行('powershell.exe',参数,不中止)
            return 原生选择工具.输出路径(结果['stdout'])
        #Linux 先 zenity，缺命令再 kdialog。退出码 1 是取消
        if 平台=='linux':
            try:
                参数=['--file-selection','--directory','--title='+对话框标题]
                结果=运行('zenity',参数,不中止)
                return 原生选择工具.输出路径(结果['stdout'])
            except Exception as 错误:
                if 原生选择工具.是取消(错误):
                    return None
                if not 原生选择工具.是缺命令(错误):
                    raise
            try:
                参数=['--getexistingdirectory','.','--title',对话框标题]
                结果=运行('kdialog',参数,不中止)
                return 原生选择工具.输出路径(结果['stdout'])
            except Exception as 错误:
                if 原生选择工具.是取消(错误):
                    return None
                if 原生选择工具.是缺命令(错误):
                    raise 目录选择器原生错误('没有可用的原生目录选择器，请安装 zenity 或 kdialog')
                raise
        raise 目录选择器原生错误(f'当前平台不支持原生目录选择：{平台}')

class 原生目录选择器(目录选择器):
    '能力对象在服务存活期间保持同一身份'
    def __init__(自身,上下文:上下文,配置:object=None):
        '登记 directoryPicker。加载器传入的配置这里不读'
        super().__init__(上下文)
        自身.原生能力=原生能力()

    def 能力(自身)->原生能力:
        '返回稳定的 native 能力对象'
        return 自身.原生能力

default=原生目录选择器
