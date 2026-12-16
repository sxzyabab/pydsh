'结构桩用的工作目录。不检查磁盘，也不写会话'
import os

__all__=['目录桩']

class 目录桩:
    '头里有 cwd 就用它，否则用构造时的回退目录'
    def __init__(自身,回退):
        '记下回退目录'
        自身.默认目录=回退
        自身.defaultDirectory=回退

    def 取当前目录(自身,会话):
        '头里有 cwd 就用它，否则用回退'
        目录=会话.header.get('cwd')
        if 目录 is None:
            return 自身.默认目录
        return 目录

    def ensure(自身,智能体,信号=None):
        '不创建目录，直接返回当前目录'
        return 自身.取当前目录(智能体.session)

    @classmethod
    def 挂上(类,上下文,默认目录=None):
        '把目录桩登记成 workingDirectory'
        if 默认目录 is None:
            默认目录=os.getcwd()
        上下文.提供服务('workingDirectory',类(默认目录))
