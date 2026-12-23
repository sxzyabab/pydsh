'按一次启动采样的本机事实决定挂 native 还是 browse。页面由 pywebbridge 画'
from __future__ import annotations
from dataclasses import dataclass as 数据类

__all__=['解析目录选择后端','选择事实']

@数据类(frozen=True)
class 选择事实:
    '一次启动采样到的平台、SSH、环境与 Linux 选择器'
    平台:str
    经ssh:bool
    环境:object
    有Linux选择器:bool

def 环境有值(环境值:object)->bool:
    '已设置且不是空字符串才算有显示环境。空字符串按未设置'
    if 环境值 is None or 环境值=='':
        return False
    return True

def 解析目录选择后端(事实:选择事实)->str:
    'SSH 拉起，或本机没有可服务的显示时为 browse，否则为 native'
    if 事实.经ssh:
        return 'browse'
    平台=事实.平台
    if 平台=='darwin' or 平台=='win32':
        return 'native'
    if 平台!='linux' or not 事实.有Linux选择器:
        return 'browse'
    环境=事实.环境
    显示=环境['DISPLAY'] if 'DISPLAY' in 环境 else None
    wayland=环境['WAYLAND_DISPLAY'] if 'WAYLAND_DISPLAY' in 环境 else None
    if 环境有值(显示) or 环境有值(wayland):
        return 'native'
    return 'browse'
