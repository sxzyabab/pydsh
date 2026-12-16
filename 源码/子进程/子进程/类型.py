from typing import Literal,NotRequired,TypedDict#线协议记录

__all__=(
    '托管环境前缀',
    '一路收集','溢出配置','收集模式','三路输入输出','启动规格','退出事实','一次读取','收集输出集合',
    '句柄',
    '终端启动规格','前台组','终端活动','终端环境',
)

托管环境前缀='DSH_'#Harness 托管环境名的前缀，擦洗时整段去掉

class 一路收集(TypedDict):#一路已捕获流
    text:str#截断时保留尾部
    truncated:bool#text 是否丢掉过字节
    spillPath:NotRequired[str]#仍完整时的溢出文件

class 溢出配置(TypedDict):#完整流溢出文件
    maxBytes:int#超过则丢掉已不完整的溢出文件

class 收集模式(TypedDict):#有界内存收集
    maxBytes:int#内存尾上限，溢出时留尾部
    spill:NotRequired[溢出配置]#缺省则不写溢出文件

class 三路输入输出(TypedDict):#每路处置都由调用方写明
    stdin:object#ignore、pipe，或带 data 的批处理
    stdout:object#pipe、inherit，或收集模式
    stderr:object#pipe、inherit，或收集模式
    control:NotRequired[Literal['pipe']]#可选独立字节通道

class 启动规格(TypedDict):#完全指定的派生请求
    argv:list#argv[0] 是程序，不经命令解释器
    cwd:str
    stdio:三路输入输出
    graceMs:int#退出后排空的宽限毫秒
    signal:NotRequired[object]#不拿来停进程
    env:NotRequired[dict]#叠到擦洗后父环境上的显式条目

class 退出事实(TypedDict):#进程关闭后的退出事实
    exitCode:int|None#因信号死亡时为 None
    signal:str|None#正常退出时为 None

class 一次读取(TypedDict):#按整路流偏移的一次读取
    text:str#有损时是整段保留尾部
    nextOffset:int#下次继续的整路流偏移
    lossy:bool#请求偏移已滑出内存尾
    spillPath:NotRequired[str]#溢出文件仍完整时给出

class 收集输出集合(TypedDict):#只有按收集模式启动的那几路
    stdout:NotRequired[object]#有自偏移读取
    stderr:NotRequired[object]#有自偏移读取

class 句柄:
    '管道归调用方。终止只等到提供方管理的进程范围自己退出'
    pid=None#失败为-1
    stdin=None#仅pipe
    stdout=None#仅pipe
    stderr=None#仅pipe
    control=None#失败可缺
    collected=None#退出后仍可读
    done=None#关闭时兑现

    def 终止(自身):
        '幂等。等到进程范围自己退出，不发信号'
        raise NotImplementedError('句柄.终止')

    def 等待退出(自身,信号=None):
        '阻塞到进程范围自己退出则为真。信号不往下传，也不拿来中止'
        raise NotImplementedError('句柄.等待退出')

class 终端启动规格(TypedDict):#终端派生请求
    argv:list#argv[0] 是程序
    cwd:str#执行世界里的工作目录
    env:NotRequired[dict]#叠在擦洗之后
    rows:int#初始行数
    cols:int#初始列数
    terminalType:str#经 TERM 交给子进程
    shellActivity:NotRequired[bool]#是否观测交互命令解释器
    graceMs:int#会话拆除不再用它发信号
    signal:NotRequired[object]#不拿来停进程

class 前台组(TypedDict):#当前前台进程组
    processGroupId:int#终端驱动给出的组号
    inputWaiting:bool#能否证明该组正在等终端输入

class 终端活动(TypedDict):#命令解释器忙闲
    state:str#idle、busy、unknown
    revision:int#观测变化时递增

class 终端环境(TypedDict):#命令解释器选择事实
    platform:Literal['posix','windows']#路径与参数按哪一族解释
    defaultShell:NotRequired[str]#能解析到时的登录或环境所选解释器
