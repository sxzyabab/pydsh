'命令解释器共用的数据形态：收集流、规格与前台结果'
from __future__ import annotations
lazy from dataclasses import dataclass as 数据类
lazy from ...配置.配置 import 设置命名空间工具
lazy from .渲染 import 一路输出

__all__=[
    '托管环境前缀','命令解释器设置命名空间','收集流','隔离事实','到期分类',
    '命令请求','执行规格','进程结果',
]

托管环境前缀='DSH_'
命令解释器设置命名空间=设置命名空间工具.设置命名空间('shell')

@数据类(frozen=True)
class 收集流:
    '一次派生交给句柄的标准输出和标准错误'
    标准输出:object
    标准误:object

@数据类(frozen=True)
class 隔离事实:
    '一次隔离包装留在执行器上的事实，进程结束时再读'
    模式:str
    强制:object
    拒绝签名:object
    运行器失败规则:object
    运行器程序:str
    工作目录:str

@数据类(frozen=True)
class 到期分类:
    '这次等待是超时还是中止。只供组装句柄结果'
    已超时:bool
    已中止:bool

@数据类(frozen=True)
class 命令请求:
    '调用方交给解析的请求。缺席字段由执行器补全'
    命令:str
    工作目录:object=None
    超时毫秒:object=None
    标准输出上限:object=None
    沙箱政策:object=None
    到期:object=None
    标准输入:object=None
    环境:object=None
    托管环境:object=None

    @classmethod
    def 从原始(类,数据:object)->命令请求:
        '从工具或插件请求字典读入'
        if type(数据) is not dict:
            raise TypeError('命令请求必须是对象')
        if 'command' not in 数据:
            raise TypeError('命令请求需要 command')
        return 类(
            数据['command'],
            数据['workdir'] if 'workdir' in 数据 else None,
            数据['timeoutMs'] if 'timeoutMs' in 数据 else None,
            数据['stdoutMaxBytes'] if 'stdoutMaxBytes' in 数据 else None,
            数据['sandboxPolicy'] if 'sandboxPolicy' in 数据 else None,
            数据['onExpiry'] if 'onExpiry' in 数据 else None,
            数据['stdin'] if 'stdin' in 数据 else None,
            数据['env'] if 'env' in 数据 else None,
            数据['dshEnv'] if 'dshEnv' in 数据 else None,
        )

@数据类
class 执行规格:
    '补全工作目录和超时后的执行请求。沙箱子类会改沙箱政策'
    命令:str
    工作目录:str
    超时毫秒:object
    标准输出上限:object
    沙箱政策:object=None
    到期:object=None
    标准输入:object=None
    环境:object=None
    托管环境:object=None

@数据类(frozen=True)
class 进程结果:
    '一次前台结局。沙箱由包装盖到出包字典上，不进这个类'
    退出码:object
    信号:object
    已超时:bool
    已中止:bool
    超时毫秒:object
    标准输出:一路输出
    标准错误:一路输出
    沙箱:object=None

    def 转字典(自身)->dict:
        '出包原键 exitCode、signal、timedOut、aborted、timeoutMs、stdout、stderr；有沙箱才带 sandbox'
        字典={
            'exitCode':自身.退出码,
            'signal':自身.信号,
            'timedOut':自身.已超时,
            'aborted':自身.已中止,
            'timeoutMs':自身.超时毫秒,
            'stdout':自身.标准输出.转字典(),
            'stderr':自身.标准错误.转字典(),
        }
        if 自身.沙箱 is not None:
            字典['sandbox']=自身.沙箱.成句柄字典()
        return 字典
