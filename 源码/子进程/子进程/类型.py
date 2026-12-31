'''子进程缝的启动规格、退出事实、收集结果与终端事实。进程内只传这些对象，线路键只出现在从原始与转字典。'''
from __future__ import annotations
lazy from dataclasses import dataclass as 数据类
lazy from .异常 import 子进程错误

__all__=(
    '托管环境前缀',
    '一路收集','溢出配置','收集模式','标准输入批','三路输入输出','启动规格','退出事实','一次读取','收集输出集合',
    '句柄','进程环境',
    '终端启动规格','前台组','终端活动','终端环境',
)

托管环境前缀='DSH_'#Harness 托管环境名的前缀，擦洗时整段去掉


@数据类(frozen=True)
class 进程环境:
    '一份环境表。进程内按条目读，交给操作系统时再转字典'
    项:tuple

    @classmethod
    def 从原始(类,数据:object)->进程环境:
        '从环境字典读出'
        if 数据 is None:
            return 类(())
        if type(数据) is not dict:
            raise 子进程错误('环境必须是对象','SUBPROCESS_INVALID_ARGV')
        条目=[]
        for 键名,取值 in 数据.items():
            条目.append((键名,取值))
        return 类(tuple(条目))

    def 转字典(自身)->dict:
        '写成环境字典。值为 None 的墓碑不出现'
        结果={}
        for 键名,取值 in 自身.项:
            if 取值 is not None:
                结果[键名]=取值
        return 结果

    def 取值(自身,键名:str)->object:
        '按名取值。没有则 None'
        for 现名,现值 in 自身.项:
            if 现名==键名:
                return 现值
        return None


@数据类(frozen=True)
class 一路收集:
    '一路已捕获流'
    文本:str
    已截断:bool
    溢出路径:str|None=None

    def 转字典(自身)->dict:
        '写成线路字典。没有溢出路径时省略该键'
        结果={'text':自身.文本,'truncated':自身.已截断}
        if 自身.溢出路径 is not None:
            结果['spillPath']=自身.溢出路径
        return 结果


@数据类(frozen=True)
class 溢出配置:
    '完整流溢出文件配置'
    最大字节:int

    def 转字典(自身)->dict:
        '写成线路字典'
        return {'maxBytes':自身.最大字节}


@数据类(frozen=True)
class 收集模式:
    '一路输出的有界内存收集'
    最大字节:int
    溢出:溢出配置|None=None

    @classmethod
    def 从原始(类,数据:object)->收集模式:
        '从收集模式字典读出'
        if type(数据) is not dict:
            raise 子进程错误('收集模式必须是对象','SUBPROCESS_INVALID_ARGV')
        if 'maxBytes' not in 数据:
            raise 子进程错误('收集模式需要 maxBytes','SUBPROCESS_INVALID_ARGV')
        溢出=None
        if 'spill' in 数据 and 数据['spill'] is not None:
            溢出数据=数据['spill']
            if type(溢出数据) is not dict or 'maxBytes' not in 溢出数据:
                raise 子进程错误('溢出配置需要 maxBytes','SUBPROCESS_INVALID_ARGV')
            溢出=溢出配置(溢出数据['maxBytes'])
        return 类(数据['maxBytes'],溢出)

    def 转字典(自身)->dict:
        '写成线路字典。没有溢出时省略该键'
        结果={'maxBytes':自身.最大字节}
        if 自身.溢出 is not None:
            结果['spill']=自身.溢出.转字典()
        return 结果


@数据类(frozen=True)
class 标准输入批:
    '一次写完即关的标准输入'
    数据:object


@数据类(frozen=True)
class 三路输入输出:
    '每路 stdio 处置'
    标准输入:object
    标准输出:object
    标准错误:object
    控制:str|None=None

    @classmethod
    def 从原始(类,数据:object)->三路输入输出:
        '从 stdio 字典读出'
        if type(数据) is not dict:
            raise 子进程错误('stdio 必须是对象','SUBPROCESS_INVALID_ARGV')
        标准输入=数据['stdin'] if 'stdin' in 数据 else None
        if type(标准输入) is dict:
            标准输入=标准输入批(标准输入['data'] if 'data' in 标准输入 else '')
        标准输出=数据['stdout'] if 'stdout' in 数据 else None
        if type(标准输出) is dict:
            标准输出=收集模式.从原始(标准输出)
        标准错误=数据['stderr'] if 'stderr' in 数据 else None
        if type(标准错误) is dict:
            标准错误=收集模式.从原始(标准错误)
        控制=数据['control'] if 'control' in 数据 else None
        return 类(标准输入,标准输出,标准错误,控制)

    def 转字典(自身)->dict:
        '写成线路字典。没有控制通道时省略该键'
        标准输入=自身.标准输入
        if type(标准输入) is 标准输入批:
            标准输入={'data':标准输入.数据}
        标准输出=自身.标准输出
        if type(标准输出) is 收集模式:
            标准输出=标准输出.转字典()
        标准错误=自身.标准错误
        if type(标准错误) is 收集模式:
            标准错误=标准错误.转字典()
        结果={'stdin':标准输入,'stdout':标准输出,'stderr':标准错误}
        if 自身.控制 is not None:
            结果['control']=自身.控制
        return 结果


@数据类(frozen=True)
class 启动规格:
    '完全指定的派生请求。本缝不套默认值'
    参数:tuple
    工作目录:str
    标准流:三路输入输出
    宽限毫秒:int
    环境:进程环境|None=None

    @classmethod
    def 从原始(类,数据:object)->启动规格:
        '从启动规格字典读出'
        if type(数据) is not dict:
            raise 子进程错误('启动规格必须是对象','SUBPROCESS_INVALID_ARGV')
        参数=tuple(数据['argv']) if 'argv' in 数据 and 数据['argv'] is not None else ()
        工作目录=数据['cwd'] if 'cwd' in 数据 else ''
        标准流=三路输入输出.从原始(数据['stdio'] if 'stdio' in 数据 else {})
        宽限毫秒=数据['graceMs'] if 'graceMs' in 数据 else 0
        环境=None
        if 'env' in 数据 and 数据['env'] is not None:
            环境=进程环境.从原始(数据['env'])
        return 类(参数,工作目录,标准流,宽限毫秒,环境)

    def 转字典(自身)->dict:
        '写成线路字典。没有环境时省略该键'
        结果={'argv':list(自身.参数),'cwd':自身.工作目录,'stdio':自身.标准流.转字典(),'graceMs':自身.宽限毫秒}
        if 自身.环境 is not None:
            结果['env']=自身.环境.转字典()
        return 结果


@数据类(frozen=True)
class 退出事实:
    '已关闭进程的退出事实'
    退出码:int|None
    信号:str|None

    def 转字典(自身)->dict:
        '写成线路字典'
        return {'exitCode':自身.退出码,'signal':自身.信号}

    @classmethod
    def 从原始(类,数据:object)->退出事实:
        '从退出事实字典读出'
        if type(数据) is not dict:
            raise 子进程错误('退出事实必须是对象','SUBPROCESS_INVALID_ARGV')
        退出码=数据['exitCode'] if 'exitCode' in 数据 else None
        信号=数据['signal'] if 'signal' in 数据 else None
        return 类(退出码,信号)


@数据类(frozen=True)
class 一次读取:
    '一次增量读取结果'
    文本:str
    下一偏移:int
    有损:bool
    溢出路径:str|None=None

    def 转字典(自身)->dict:
        '写成线路字典。没有溢出路径时省略该键'
        结果={'text':自身.文本,'nextOffset':自身.下一偏移,'lossy':自身.有损}
        if 自身.溢出路径 is not None:
            结果['spillPath']=自身.溢出路径
        return 结果


@数据类(frozen=True)
class 收集输出集合:
    '收集模式流的读取器。没有按收集模式启动的那一路为 None'
    标准输出:object=None
    标准错误:object=None


class 句柄:
    '一次派生的存活进程。管道归调用方。终止只等到提供方管理的进程范围自己退出'
    def __init__(自身):
        '失败时进程号为 -1，其余槽为空'
        自身.进程号=-1
        自身.标准输入=None
        自身.标准输出=None
        自身.标准错误=None
        自身.控制=None
        自身.收集=None
        自身.完成=None

    def 终止(自身):
        '幂等。等到进程范围自己退出，不发信号'
        raise NotImplementedError('句柄.终止')

    def 等待退出(自身,信号:object=None)->bool:
        '阻塞到进程范围自己退出则为真。信号不往下传，也不拿来中止'
        raise NotImplementedError('句柄.等待退出')


@数据类(frozen=True)
class 终端启动规格:
    '完全指定的终端进程启动'
    参数:tuple
    工作目录:str
    行数:int
    列数:int
    终端类型:str
    宽限毫秒:int
    环境:进程环境|None=None
    观测命令活动:bool=False

    @classmethod
    def 从原始(类,数据:object)->终端启动规格:
        '从终端启动规格字典读出'
        if type(数据) is not dict:
            raise 子进程错误('终端启动规格必须是对象','SUBPROCESS_INVALID_ARGV')
        参数=tuple(数据['argv']) if 'argv' in 数据 and 数据['argv'] is not None else ()
        工作目录=数据['cwd'] if 'cwd' in 数据 else ''
        行数=数据['rows'] if 'rows' in 数据 else 0
        列数=数据['cols'] if 'cols' in 数据 else 0
        终端类型=数据['terminalType'] if 'terminalType' in 数据 else ''
        宽限毫秒=数据['graceMs'] if 'graceMs' in 数据 else 0
        环境=None
        if 'env' in 数据 and 数据['env'] is not None:
            环境=进程环境.从原始(数据['env'])
        观测=False
        if 'shellActivity' in 数据 and 数据['shellActivity'] is True:
            观测=True
        return 类(参数,工作目录,行数,列数,终端类型,宽限毫秒,环境,观测)


@数据类(frozen=True)
class 前台组:
    '终端当前前台进程组事实'
    进程组号:int
    在等输入:bool

    def 转字典(自身)->dict:
        '写成线路字典'
        return {'processGroupId':自身.进程组号,'inputWaiting':自身.在等输入}


@数据类(frozen=True)
class 终端活动:
    '终端活动观测'
    状态:str
    修订:int

    def 转字典(自身)->dict:
        '写成线路字典'
        return {'state':自身.状态,'revision':自身.修订}


@数据类(frozen=True)
class 终端环境:
    '提供方执行环境里的命令解释器选择事实'
    平台:str
    默认解释器:str|None=None

    def 转字典(自身)->dict:
        '写成线路字典。没有默认解释器时省略该键'
        结果={'platform':自身.平台}
        if 自身.默认解释器 is not None:
            结果['defaultShell']=自身.默认解释器
        return 结果
