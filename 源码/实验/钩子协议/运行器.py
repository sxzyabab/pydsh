'运行选项是一次钩子执行的配置。运行结果带解码后的钩子输出和墙钟毫秒'
from __future__ import annotations
lazy from collections.abc import Callable as 可调用
lazy from ...基础设施.通用工具 import 紧凑json编码
lazy from ...命令.命令 import 命令请求
lazy from .编解码 import 钩子输出工具
lazy from .类型 import 运行结果

默认钩子超时毫秒=600000#单条钩子的参考默认超时，10 分钟

class 运行器工具:
    '一次钩子命令的执行与输出读取'
    @staticmethod
    def 读取文本(捕获:object)->str:
        '从一路输出取出文本'
        if 捕获 is None:
            return ''
        return 捕获.文本

    @staticmethod
    def 执行钩子(外壳:object,钩子:object,选项:object,现在:可调用)->运行结果:
        '用序列化 stdin 执行钩子并解码其结果。钩子自己的秒级超时覆盖默认值；基础设施拒绝变成没有退出码的结果。现在() 返回单调纳秒'
        #超时：钩子给了秒就换算，否则用默认毫秒
        开始=现在()
        if 钩子.超时秒 is not None:
            超时毫秒=int(钩子.超时秒*1000)
        else:
            超时毫秒=选项.默认超时毫秒
        载荷文本=紧凑json编码(选项.载荷)
        if 选项.末尾换行 is True:
            载荷文本=载荷文本+'\n'
        请求=命令请求(钩子.命令,选项.工作目录,超时毫秒,None,None,None,载荷文本,选项.环境,None)
        #跑命令；基础设施拒绝变成没有退出码的结果
        try:
            结果=外壳.运行(外壳.解析(请求))
            return 运行结果(
                钩子输出工具.解析钩子输出(结果.退出码,运行器工具.读取文本(结果.标准输出),运行器工具.读取文本(结果.标准错误),选项.期望事件名),
                (现在()-开始)//1000000,
            )
        except Exception as 错误:
            #命令包异常基类随 bash/powershell 实现变化，契约未钉死到单一类型；基础设施拒绝必须变成非阻断结果
            消息=str(错误)
            return 运行结果(钩子输出工具.解析钩子输出(None,'',消息), (现在()-开始)//1000000)
