'命令定义身份与一次执行的配对 id。运行时就是原字符串'
from __future__ import annotations


class 命令定义标识工具:
    '插件自己的命令定义身份，与命令名和文案无关'

    @staticmethod
    def 命令定义标识(标识:str)->str:
        '插件自己的命令定义身份，与命令名和文案无关'
        return 标识


def 命令标识(标识:str)->str:
    '一次执行的 command/run 与 command/done 共用的配对 id'
    return 标识
