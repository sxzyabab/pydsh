'父侧如何拉起本包引导入口，以及引导前的环境'
from __future__ import annotations
lazy import importlib.util,os,sys
lazy from .启动 import 子环境工具

运行器环境键='DSH_SUBPROCESS_RUNNER'#私有 runner 选择器
运行器请求环境键='DSH_SUBPROCESS_RUNNER_REQUEST'#Windows 启动请求的私有定位
Windows运行器选择='windows'#Windows 作业运行器哨兵
运行器控制前缀=('NODE_','TSX_')#引导前清掉的控制前缀

class 运行器启动工具:
    '父侧拉起引导入口时解析调用'

    @staticmethod
    def 解析运行器调用()->list:
        '当前解释器以模块方式拉起本包引导入口'
        #引导入口是包内模块：按脚本路径执行时 __package__ 为空，文件顶部的相对导入当场失败。
        #运行器连启动请求都没读就退出，父侧只能看见它没交回结果。所以走 -m
        return [sys.executable,'-m',__package__+'.引导入口']

def 运行器调用可用(调用:list|None=None)->bool:
    '不执行探针模式地检查运行器可执行文件与入口能否解析'
    if 调用 is None:
        调用=运行器启动工具.解析运行器调用()
    try:
        可执行=调用[0]
        if os.path.isabs(可执行) and (not os.path.isfile(可执行) or not os.access(可执行,os.X_OK)):
            return False
        if '-m' in 调用:
            #模块方式的入口没有可核对的脚本路径，只能确认解释器能解析出这个模块名
            下标=调用.index('-m')
            if 下标+1>=len(调用):
                return False
            return importlib.util.find_spec(调用[下标+1]) is not None
        入口=调用[-1]
        if 入口!=可执行 and os.path.isabs(入口) and not os.access(入口,os.R_OK):
            return False
        return True
    except (OSError,ImportError,ValueError):
        return False

def 运行器环境(选择器:str,调用:list|None=None,请求路径:str|None=None)->dict:
    '构建引导安全环境；目标覆盖经请求到达，私有启动请求定位单独加一条'
    环境=子环境工具.子环境().转字典()
    清掉=[]
    for 环境名 in 环境:
        规范=环境名.upper()
        for 前缀 in 运行器控制前缀:
            if 规范.startswith(前缀):
                清掉.append(环境名)
                break
    for 环境名 in 清掉:
        环境.pop(环境名,None)
    环境[运行器环境键]=选择器
    环境['SYSTEMD_LOG_TARGET']='null'
    if 请求路径 is not None:
        环境[运行器请求环境键]=请求路径
    return 环境

def 消费运行器选择(环境:object=None)->str|None:
    '读出并删掉私有选择器。没有则 None'
    if 环境 is None:
        环境=os.environ
    if 运行器环境键 not in 环境:
        return None
    选择=环境[运行器环境键]
    del 环境[运行器环境键]
    return 选择

def 消费运行器请求(环境:object=None)->str|None:
    '读出并删掉私有启动请求定位。没有则 None'
    if 环境 is None:
        环境=os.environ
    if 运行器请求环境键 not in 环境:
        return None
    定位=环境[运行器请求环境键]
    del 环境[运行器请求环境键]
    return 定位

def 解析运行器目标参数(参数表:list)->list:
    '私有分隔符之后才是目标 argv'
    if len(参数表)<2 or 参数表[0]!='--':
        raise RuntimeError('子进程运行器要求在私有 -- 之后给出目标参数')
    return list(参数表[1:])
