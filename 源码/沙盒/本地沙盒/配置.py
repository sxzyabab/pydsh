'本地沙箱提供方的内部平台配置构建器'
from __future__ import annotations
from typing import TYPE_CHECKING as 仅类型检查
from ..沙盒 import 工作区可写根,可写根
from .landlock入口 import 授权参数 as landlock授权参数,文件系统授权 as landlock文件系统授权
if 仅类型检查:
    from ..沙盒策略 import 沙箱政策

def bwrap配置参数(政策:沙箱政策)->list:
    '为一份政策构建 bwrap 参数。/tmp 是本后端自己的 tmpfs，不走共用临时区'
    参数=['--ro-bind','/','/','--dev','/dev','--unshare-pid','--proc','/proc','--die-with-parent']
    if 政策.模式=='workspace-write':
        参数.extend(['--tmpfs','/tmp'])
        for 根 in 工作区可写根(政策):
            参数.extend(['--bind',根,根])
    return 参数

def landlock配置参数(政策:沙箱政策)->list:
    """为一份文件效果政策构建 Landlock 启动器授权。
    /tmp 由本后端写入可写列表，工作区与附加目录来自工作区可写根
    """
    读写=['/dev/null']
    if 政策.模式=='workspace-write':
        读写.extend(['/tmp',*工作区可写根(政策)])
    return landlock授权参数(landlock文件系统授权(['/'],读写))

def sbpl字符串(路径:str)->str:
    '把一条路径引成 SBPL 字符串字面量'
    return '"'+路径.replace('\\','\\\\').replace('"','\\"')+'"'

def seatbelt配置参数(政策:沙箱政策)->list:
    """为一份政策构建 sandbox-exec 参数与 SBPL 配置。
    可写范围与文件系统围栏共用可写根，避免一边能写临时区、另一边不能
    """
    形式=[
        '(version 1)',
        '(allow default)',
        '(deny file-write*)',
        '(allow file-write* (literal '+sbpl字符串('/dev/null')+'))',
    ]
    根列表=可写根(政策)
    if len(根列表)>0:
        子路径=' '.join('(subpath '+sbpl字符串(根)+')' for 根 in 根列表)
        形式.append('(allow file-write* '+子路径+')')
    return ['-p',' '.join(形式)]
