'命令解释器共用的数据形态：收集流、规格与前台结果'
from dataclasses import dataclass as 数据类
from ...配置.配置 import 设置命名空间
from .渲染 import 一路输出

__all__=[
    '托管环境前缀','命令解释器设置命名空间','收集流','隔离事实','到期分类',
    '溢出配置','收集模式','三路输入输出','启动规格','执行规格','进程结果',
]

托管环境前缀='DSH_'
命令解释器设置命名空间=设置命名空间('shell')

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
class 溢出配置:
    '完整流溢出文件的字节上限'
    最大字节:int

    def 成字典(自身):
        '子进程溢出配置原键 maxBytes'
        return {'maxBytes':自身.最大字节}

@数据类(frozen=True)
class 收集模式:
    '有界内存收集，溢出上限写在 spill'
    最大字节:int
    溢出:溢出配置

    def 成字典(自身):
        '子进程收集模式原键 maxBytes、spill'
        return {'maxBytes':自身.最大字节,'spill':自身.溢出.成字典()}

@数据类(frozen=True)
class 三路输入输出:
    '每路处置。标准输入保持子进程认的 ignore，或带 data 的字典'
    标准输入:object
    标准输出:收集模式
    标准错误:收集模式

    def 成字典(自身):
        '子进程三路输入输出原键 stdin、stdout、stderr'
        return {
            'stdin':自身.标准输入,
            'stdout':自身.标准输出.成字典(),
            'stderr':自身.标准错误.成字典(),
        }

@数据类(frozen=True)
class 启动规格:
    '完全指定的派生请求。交给子进程前成字典'
    参数表:list
    工作目录:str
    标准流:三路输入输出
    宽限毫秒:int
    环境:dict

    def 成字典(自身):
        '键对齐子进程启动规格：argv、cwd、stdio、graceMs、env'
        return {
            'argv':自身.参数表,
            'cwd':自身.工作目录,
            'stdio':自身.标准流.成字典(),
            'graceMs':自身.宽限毫秒,
            'env':自身.环境,
        }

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

    def 成字典(自身):
        '出包原键 exitCode、signal、timedOut、aborted、timeoutMs、stdout、stderr；有沙箱才带 sandbox'
        字典={
            'exitCode':自身.退出码,
            'signal':自身.信号,
            'timedOut':自身.已超时,
            'aborted':自身.已中止,
            'timeoutMs':自身.超时毫秒,
            'stdout':自身.标准输出.成字典(),
            'stderr':自身.标准错误.成字典(),
        }
        if 自身.沙箱 is not None:
            字典['sandbox']=自身.沙箱.成句柄字典()
        return 字典
