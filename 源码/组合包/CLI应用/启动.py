'启动命令行应用：解析任务调用，建基础树，挂一次性运行器'
from __future__ import annotations
from collections.abc import Callable as 可调用
import os
from ...工具.主目录路径 import 解析主目录
from ..嵌入式 import 建根上下文
from ..嵌入式 import 装上条目
from . import 运行器 as 运行器插件
from .命令行 import 命令行,准备,读启动载荷
from .条目 import 命令行基础条目

__all__=['启动命令行']


def 退出进程(码:int):
    '以该退出码结束进程'
    raise SystemExit(码)


def 启动命令行(令牌:list,收集:可调用|None=None):
    '解析任务调用，建树，运行器接管输出与退出'
    #与配置档共用同一份旗标表
    程序=命令行()
    准备(程序,令牌)
    程序.解析参数(令牌)
    载荷=读启动载荷(程序)
    主目录=解析主目录()
    上下文=建根上下文(主目录)
    上下文.提供服务('appExit',退出进程)#运行器只请求退出，不直接结束进程
    配置=载荷.成字典()#运行器配置，缺席字段保持未给
    #基础行后面追加一次性运行器，再装上这棵树
    条目=命令行基础条目(主目录,os.getcwd())
    条目.append(('headless-runner',运行器插件,配置))
    装上条目(上下文,条目,'命令行插件',{'agent-loop','headless-runner'},收集)
