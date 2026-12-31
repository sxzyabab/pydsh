'workspace-write 的可写范围只在这里推导：工作区、显式附加目录，以及各后端自己文档里的临时区'
from __future__ import annotations
lazy from typing import TYPE_CHECKING as 仅类型检查
lazy import os,tempfile
lazy from ...基础设施.通用工具 import 紧凑json编码
lazy from .异常 import 沙箱非法根错误
if 仅类型检查:
    from ..沙盒策略 import 沙箱政策

class 沙盒根工具:
    'workspace-write 的可写范围推导'

    @staticmethod
    def 规范路径(路径:str)->str:
        """强制层比较的是解析过符号链接的路径。darwin 上 /tmp 就是 /private/tmp，按拼写授权会什么都匹配不到。
        解析失败则原样返回：缺的根在它出现之前不匹配任何东西，不能另造一条调用方没写的路径
        """
        try:
            return os.path.realpath(路径)
        except OSError:
            return 路径

    @staticmethod
    def 工作区可写根(政策:沙箱政策)->tuple:
        """工作区自己的可写目录：工作区根加上显式附加目录。
        不含平台临时区。bwrap 和 Landlock 各自另授临时区，Seatbelt 与文件系统围栏走可写根
        """
        if 政策.模式!='workspace-write':
            return ()
        附加=政策.附加可写根
        附加列表=()
        if 附加 is not None:
            已核附加=[]
            for 根 in 附加:
                try:
                    物理=os.path.realpath(根)
                    是目录=os.path.isdir(物理)
                except OSError as 错误:
                    raise 沙箱非法根错误(根,f'无法读取该目录：{错误}')
                if not 是目录:
                    raise 沙箱非法根错误(根,'需要一个已存在的目录')
                词法=os.path.normcase(os.path.normpath(os.path.abspath(根)))
                if os.path.normcase(os.path.normpath(物理))!=词法:
                    raise 沙箱非法根错误(根,f'请使用物理目录路径 {紧凑json编码(物理)}；不支持符号链接授权')
                已核附加.append(物理)
            附加列表=tuple(已核附加)
        return tuple(dict.fromkeys((沙盒根工具.规范路径(政策.工作区根),*附加列表)))

    @staticmethod
    def 可写根(政策:沙箱政策)->tuple:
        'read-only 为空。workspace-write 再加宿主 /tmp 和每用户临时目录'
        if 政策.模式!='workspace-write':
            return ()
        return tuple(dict.fromkeys((*沙盒根工具.工作区可写根(政策),沙盒根工具.规范路径('/tmp'),沙盒根工具.规范路径(tempfile.gettempdir()))))

