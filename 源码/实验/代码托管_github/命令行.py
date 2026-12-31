'gh 运行器的失败类型，以及标准输出末尾换行处理'
from __future__ import annotations

__all__=['命令不可用错误','命令超时错误','命令输出超限错误','命令输出工具']

class 命令不可用错误(Exception):
    'gh 可执行文件无法启动，例如没有安装'

class 命令超时错误(Exception):
    '一次调用超过 timeoutMs。进程继续跑到自己结束'

class 命令输出超限错误(Exception):
    '一路输出超过 maxOutputBytes。进程继续跑到自己结束'

class 命令输出工具:
    '命令标准输出与标准错误的末尾换行处理'
    @staticmethod
    def 去掉末尾换行(文本:str)->str:
        '去掉末尾一个换行，与 gh 运行器交付的标准输出一致'
        if 文本.endswith('\n'):
            文本=文本[:-1]
        if 文本.endswith('\r'):
            文本=文本[:-1]
        return 文本
