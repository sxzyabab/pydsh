'本地沙箱提供方的内部平台配置构建器'
from __future__ import annotations
lazy from typing import TYPE_CHECKING as 仅类型检查
lazy from ..沙盒 import 沙盒根工具
if 仅类型检查:
    from ..沙盒策略 import 沙箱政策

class 本地沙盒配置工具:
    '本地沙箱提供方的内部平台配置构建'

    @staticmethod
    def bwrap配置参数(政策:沙箱政策)->list:
        '为一份政策构建 bwrap 参数。/tmp 是本后端自己的 tmpfs，不走共用临时区'
        参数=['--ro-bind','/','/','--dev','/dev','--unshare-pid','--proc','/proc','--die-with-parent']
        if 政策.模式=='workspace-write':
            参数.extend(['--tmpfs','/tmp'])
            for 根 in 沙盒根工具.工作区可写根(政策):
                参数.extend(['--bind',根,根])
        return 参数

    @staticmethod
    def seatbelt配置参数(政策:沙箱政策)->list:
        """为一份政策构建 sandbox-exec 参数与 SBPL 配置。
        可写范围与文件系统围栏共用可写根，避免一边能写临时区、另一边不能
        """
        形式=[
            '(version 1)',
            '(allow default)',
            '(deny file-write*)',
            '(allow file-write* (literal '+本地沙盒配置工具.sbpl字符串('/dev/null')+'))',
        ]
        根列表=沙盒根工具.可写根(政策)
        if len(根列表)>0:
            子路径=' '.join('(subpath '+本地沙盒配置工具.sbpl字符串(根)+')' for 根 in 根列表)
            形式.append('(allow file-write* '+子路径+')')
        return ['-p',' '.join(形式)]

    @staticmethod
    def sbpl字符串(路径:str)->str:
        '把一条路径引成 SBPL 字符串字面量'
        return '"'+路径.replace('\\','\\\\').replace('"','\\"')+'"'

