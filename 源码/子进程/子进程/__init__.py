'子进程服务。句柄是一次派生的存活进程，收集是按偏移读的标准流，退出事实是进程关闭后的退出码和信号'
from __future__ import annotations
lazy from typing import TYPE_CHECKING as 仅类型检查
lazy import os,re
lazy from ...依赖.cordis import 服务
lazy from ...工具.http代理 import 子进程代理环境
lazy from .类型 import (
    托管环境前缀,句柄,进程环境,启动规格,终端启动规格,终端环境,前台组,退出事实,终端活动,
    溢出配置,收集模式,标准输入批,三路输入输出,一次读取,收集输出集合,
)
lazy from .异常 import 子进程错误,可执行未找到错误
lazy from .控制 import 子进程控制描述符,子进程控制环境,打开继承控制通道
lazy from . import (
    异常,
    控制,
    类型,
)
if 仅类型检查:
    from ...依赖.cordis import 上下文

__all__=(
    '敏感环境模式','父环境工具','子进程运行时','句柄','进程环境','启动规格','终端启动规格',
    '前台组','退出事实','终端活动','终端环境','子进程错误','可执行未找到错误','托管环境前缀',
    '溢出配置','收集模式','标准输入批','三路输入输出','一次读取','收集输出集合',
)

敏感环境模式=re.compile(r'KEY|PASSWORD|SECRET|TOKEN',re.I|re.ASCII)#各启动器共用这一份

class 父环境工具:
    '擦洗父进程环境，留下 PATH、HOME、locale 和代理'

    @staticmethod
    def 擦洗父环境()->进程环境:
        '环境基座留下 PATH、HOME、locale 和代理。显式 env 在擦洗之后再合并，名字比较大小写不敏感'
        条目=[]
        for 环境键,环境值 in os.environ.items():
            if 环境值 is not None and 敏感环境模式.search(环境键) is None and not 环境键.upper().startswith((托管环境前缀,'PYDSH_')):
                条目.append((环境键,环境值))
        环境=进程环境(tuple(条目)).转字典()
        for 代理名,代理值 in 子进程代理环境().items():
            if 代理值 is None:#None 表示用户从未设置
                if 代理名 in 环境:
                    del 环境[代理名]
            else:
                环境[代理名]=代理值
        结果=[]
        for 环境键,环境值 in 环境.items():
            结果.append((环境键,环境值))
        return 进程环境(tuple(结果))

class 子进程运行时(服务):
    '一个上下文一个实现。拆掉时只等进程自己退出，不再发信号'
    def __init__(自身,上下文:上下文):
        '登记名为 subprocess 的服务'
        super().__init__(上下文,'subprocess')#服务名是线协议，不翻译

    def 解析可执行文件(自身,命令:str,环境:object=None,信号:object=None)->str:
        '绝对路径直接核验，裸名走擦洗后的 PATH。带分隔符的相对路径拒绝'
        raise NotImplementedError('子进程运行时.解析可执行文件')

    def 终端环境(自身,信号:object=None)->终端环境:
        '只返回平台和默认解释器。查找与分配另算'
        raise NotImplementedError('子进程运行时.终端环境')

    def 启动(自身,规格:启动规格)->句柄:
        '规格自行写全，这里不补默认值'
        raise NotImplementedError('子进程运行时.启动')

    def 启动终端(自身,规格:终端启动规格)->object:
        '分配终端并启动所拥有的进程会话'
        raise NotImplementedError('子进程运行时.启动终端')

default=子进程运行时#Cordis 插件槽
