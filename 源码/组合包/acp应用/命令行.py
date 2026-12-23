'ACP 应用的零选项命令行'
from __future__ import annotations
from ...启动.命令行 import 命令

__all__=['ACP命令']


def ACP命令()->命令:
    '构建本应用的零选项命令与帮助'
    return (命令()
        .设置程序名('dsh --profile acp')
        .设置描述('经 Agent Client Protocol 的 stdio 为自动化客户端提供服务。')
        .设置帮助选项('-h, --help','显示此帮助')
        .追加帮助文本('after','''
示例:
  dsh --profile acp     提供 ACP 服务直到客户端断开
''')
    )
