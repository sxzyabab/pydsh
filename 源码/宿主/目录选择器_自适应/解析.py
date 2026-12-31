'按一次启动采样的本机事实决定挂 native 还是 browse。页面由 pywebbridge 画'
from __future__ import annotations
lazy from dataclasses import dataclass as 数据类

__all__=['选择事实']

@数据类(frozen=True)
class 选择事实:
    '一次启动采样到的平台、SSH、环境与 Linux 选择器'
    平台:str
    经ssh:bool
    环境:object
    有Linux选择器:bool

class 环境工具:
    '判断显示环境变量是否算已设置'
    @staticmethod
    def 环境有值(环境值:object)->bool:
        '已设置且不是空字符串才算有显示环境。空字符串按未设置'
        if 环境值 is None or 环境值=='':
            return False
        return True
