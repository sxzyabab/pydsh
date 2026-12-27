'启动 ACP 应用：基础树加 ACP 桥，连接关闭后拆树'
from __future__ import annotations
from collections.abc import Callable as 可调用
import os
from ...acp import acp as ACP插件
from ...工具.主目录路径 import 解析主目录
from ..嵌入式 import 建根上下文,装上条目,模型选项
from .条目 import ACP基础条目
from .命令行 import ACP命令

__all__=['启动ACP']

提供方默认='deepseek-official'#随附路由
模型默认='deepseek-v4-flash'#随附模型


def 启动ACP(令牌:list,收集:可调用|None=None):
    '解析 ACP 调用，建基础树，挂桥并等连接关闭'
    程序=ACP命令()
    程序.解析参数(令牌)
    主目录=解析主目录()
    上下文=建根上下文(主目录)
    装上条目(上下文,ACP基础条目(主目录,os.getcwd()),'ACP 插件',{'agent-loop'},收集)
    #桥启动时占住 stdio 并登记拆除；对端断开后拆整棵树
    选项=模型选项(提供方默认,模型默认)
    桥=ACP插件.自动化桥(上下文,ACP插件.acp配置(provider=选项.提供方,model=选项.模型))
    桥.启动()
    桥.连接.已关闭.等待()
    上下文.纤程.拆除()
