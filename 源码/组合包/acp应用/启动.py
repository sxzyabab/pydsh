'启动 ACP 应用：基础树加 ACP 桥，连接关闭后拆树'
from __future__ import annotations
lazy from collections.abc import Callable as 可调用
lazy import os
lazy from ...acp import acp as ACP插件
lazy from ...工具.主目录路径 import 主目录路径工具
lazy from ..嵌入式 import 根上下文工具,条目装配工具,模型选项,基础条目工具
lazy from ...启动.命令行 import 命令

__all__=['启动ACP']

提供方默认='deepseek-official'#随附路由
模型默认='deepseek-v4-flash'#随附模型


def 启动ACP(令牌:list,收集:可调用|None=None):
    '解析 ACP 调用，建基础树，挂桥并等连接关闭'
    程序=(命令()
        .设置程序名('dsh --profile acp')
        .设置描述('经 Agent Client Protocol 的 stdio 为自动化客户端提供服务。')
        .设置帮助选项('-h, --help','显示此帮助')
        .追加帮助文本('after','''
示例:
  dsh --profile acp     提供 ACP 服务直到客户端断开
''')
    )
    程序.解析参数(令牌)
    主目录=主目录路径工具.解析主目录()
    上下文=根上下文工具.建根上下文(主目录)
    排除={'session-title-llm'}#ACP 没有标题面，确定性回退标题仍持久
    条目=[项 for 项 in 基础条目工具.基础条目(主目录,os.getcwd()) if 项[0] not in 排除]
    条目装配工具.装上条目(上下文,条目,'ACP 插件',{'agent-loop'},收集)
    #桥启动时占住 stdio 并登记拆除；对端断开后拆整棵树
    选项=模型选项(提供方默认,模型默认)
    桥=ACP插件.自动化桥(上下文,ACP插件.acp配置(provider=选项.提供方,model=选项.模型))
    桥.启动()
    桥.连接.已关闭.等待()
    上下文.纤程.拆除()
