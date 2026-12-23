'本文件对应上游 launch.ts：把公开的 SDK 启动选项解析成一次运行时子进程规格。字段名沿用上游 HarnessClientOptions'
from __future__ import annotations
import os,sys#路径绝对化与本进程解释器
from ...工具.主目录路径 import 主目录环境键#运行时读用户数据根的环境变量名，与全库同一处定义
from .异常 import SDK启动错误#启动选项不成一次可执行进程
from .类型 import (
    默认配置档名,
    默认初始化超时毫秒,
    默认关闭超时毫秒,
    默认流结束宽限毫秒,
    默认终止确认宽限毫秒,
)

__all__=['运行时模块名','运行时启动','取毫秒','解析运行时启动']#仅中文公开名

运行时模块名='pydsh'#python -m 加载的包名，与安装出来的控制台脚本同名

class 运行时启动:
    '一次运行时子进程的完整规格。解析时补全全部缺省，拉起时不再做决定'
    def __init__(自身,命令:str,参数:tuple,工作目录:str|None,环境:dict|None,环境追加:dict,描述:str,
        初始化超时毫秒:int|float,请求超时毫秒:int|float|None,关闭超时毫秒:int|float,流结束宽限毫秒:int|float,终止确认宽限毫秒:int|float):
        '工作目录与环境为 None 时，拉起处继承本进程'
        自身.命令=命令
        自身.参数=参数
        自身.工作目录=工作目录#None 表示不传 cwd，子进程继承本进程当前目录
        自身.环境=环境#None 表示读父进程环境；给了字典就整份替换，凭据策略归调用方
        自身.环境追加=环境追加#解析出的强制项，拉起时盖在整份环境之上
        自身.描述=描述#错误消息里的运行时身份，不含本机路径
        自身.初始化超时毫秒=初始化超时毫秒
        自身.请求超时毫秒=请求超时毫秒#None 表示一直等到回包，一个回合可以合法地跑很久
        自身.关闭超时毫秒=关闭超时毫秒#shutdown 交换上限
        自身.流结束宽限毫秒=流结束宽限毫秒#关标准输入后的收尾宽限
        自身.终止确认宽限毫秒=终止确认宽限毫秒#温和与强制终止后的确认宽限

def 取毫秒(配置:dict,配置键:str,缺省:int|float|None)->int|float|None:
    '启动选项里的正数毫秒；缺席或 None 用缺省。布尔不是数字，0 与负数拒绝'
    原始值=配置[配置键] if 配置键 in 配置 else None
    if 原始值 is None:
        return 缺省
    if isinstance(原始值,bool) or not isinstance(原始值,(int,float)) or 原始值<=0:
        raise SDK启动错误(f'启动选项 {配置键} 必须是正数毫秒')
    return 原始值

def 解析运行时启动(配置:dict,调用方目录:str)->运行时启动:
    '把公开启动选项解析成一次运行时子进程。相对路径按调用方目录解析，与上游 callerCwd 一致'
    #env 给出时整份替换父环境，凭据策略留在调用方
    子进程环境=None
    原始环境=配置['env'] if 'env' in 配置 else None
    if 原始环境 is not None:
        if not isinstance(原始环境,dict):
            raise SDK启动错误('启动选项 env 必须是字典')
        子进程环境=dict(原始环境)

    #dshHome 在此时写进环境追加，运行时不再静默继承个人主目录
    环境追加={}
    家目录=配置['dshHome'] if 'dshHome' in 配置 else None
    if 家目录 is not None:
        if not isinstance(家目录,str) or 家目录=='':
            raise SDK启动错误('启动选项 dshHome 必须是非空字符串')
        环境追加[主目录环境键]=os.path.abspath(os.path.join(调用方目录,家目录))

    #processCwd 按调用方目录收成绝对路径；缺席则拉起处继承
    工作目录=None
    进程目录=配置['processCwd'] if 'processCwd' in 配置 else None
    if 进程目录 is not None:
        工作目录=os.path.abspath(os.path.join(调用方目录,进程目录))

    #profile 缺席时补默认档
    配置档=配置['profile'] if 'profile' in 配置 else None
    if 配置档 is None:
        配置档=默认配置档名
    if not isinstance(配置档,str) or 配置档=='':
        raise SDK启动错误('启动选项 profile 必须是非空字符串')

    #patches 保持给出的顺序；命令固定为本解释器，运行时就是本仓库
    原始补丁=配置['patches'] if 'patches' in 配置 else None
    补丁列表=[] if 原始补丁 is None else 原始补丁
    if not isinstance(补丁列表,list) or not all(isinstance(补丁项,str) for 补丁项 in 补丁列表):
        raise SDK启动错误('启动选项 patches 必须是字符串列表')
    参数=['-m',运行时模块名,'--profile',配置档]
    for 补丁项 in 补丁列表:
        参数.extend(['--patch',os.path.abspath(os.path.join(调用方目录,补丁项))])
    return 运行时启动(
        命令=sys.executable,
        参数=tuple(参数),
        工作目录=工作目录,
        环境=子进程环境,
        环境追加=环境追加,
        描述=f'dsh 配置档 {配置档}',
        初始化超时毫秒=取毫秒(配置,'initializeTimeoutMs',默认初始化超时毫秒),
        请求超时毫秒=取毫秒(配置,'requestTimeoutMs',None),
        关闭超时毫秒=取毫秒(配置,'shutdownTimeoutMs',默认关闭超时毫秒),
        流结束宽限毫秒=取毫秒(配置,'disposeEofGraceMs',默认流结束宽限毫秒),
        终止确认宽限毫秒=取毫秒(配置,'disposeGraceMs',默认终止确认宽限毫秒),
    )
