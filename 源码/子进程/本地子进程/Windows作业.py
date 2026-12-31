'Windows 父侧：经引导入口与私有启动文件拉起目标。没有 Job 对象时，运行器进程就是这一次启动的所有者'
from __future__ import annotations
lazy from typing import TYPE_CHECKING as 仅类型检查
lazy import os
lazy from subprocess import Popen,DEVNULL,PIPE
lazy from threading import Event as 同步事件,Thread as 线程
lazy from types import SimpleNamespace as 简易空间
lazy from .运行器启动 import 运行器启动工具,运行器调用可用,运行器环境,Windows运行器选择
lazy from .运行器协议 import 创建启动文件,读取运行结果,运行器协议工具
lazy from .Linux范围 import Linux范围工具
lazy from .异常 import 本地子进程错误
lazy from ..子进程.类型 import 退出事实
if 仅类型检查:
    from ..子进程 import 启动规格,进程环境
    from .Linux范围 import 受管进程启动

def 探测Windows作业(内部:dict|None=None)->bool:
    '运行器可执行且入口模块可解析则视为可走 Windows 受管路径；探不成就退回较弱包含'
    if 内部 is None:
        内部={}
    try:
        调用=内部['runnerInvocation'] if 'runnerInvocation' in 内部 and 内部['runnerInvocation'] is not None else 运行器启动工具.解析运行器调用()
        return 运行器调用可用(调用)
    except Exception:
        return False

class Windows作业所有者:
    '一次 Windows 受管启动的所有者：终止靠私有标记，等待即等运行器退出'
    def __init__(自身,运行器:object,文件:dict):
        '记下运行器进程与本次启动的私有路径'
        自身.运行器=运行器
        自身.文件=文件
        自身.已停=False
        自身.已请求终止=False

    def 请求终止(自身)->bool:
        '留下终止标记让运行器整树终止目标。已经要求过、已结束或运行器已退出返回 False'
        if 自身.已请求终止 or 自身.已停 or 自身.运行器.poll() is not None:
            return False
        自身.已请求终止=True
        try:
            with open(自身.文件['terminatePath'],'x',encoding='utf-8'):
                pass
        except OSError:
            return False
        return True

    def 等待退出(自身):
        '阻塞到运行器退出'
        自身.运行器.wait()
        自身.已停=True

    def 为宿主退出终止(自身):
        '宿主退出时等到运行器自己退出'
        自身.等待退出()

    def 清理(自身):
        '移除本 spawn 的私有启动文件'
        运行器协议工具.清理启动文件(自身.文件)

def 结算运行器(文件:dict, 退出码:int|None)->退出事实:
    '按退出码与结果文件结算目标：只有正常跑完且交回 target-exit 才算目标退出'
    结果=读取运行结果(文件['resultPath'])
    if 结果 is not None:
        if 结果['type']=='error':
            raise Linux范围工具.反序列化Runner错误(结果['error'])
        if 退出码==0:
            return 退出事实(结果['exitCode'],None)
    if 退出码==0:
        raise 本地子进程错误('subprocess-local：Windows 作业运行器正常退出却没有交回结果')
    文案='没有退出码' if 退出码 is None else ('退出码 '+str(退出码))
    raise 本地子进程错误('subprocess-local：Windows 作业运行器在证明其管理范围为空之前以'+文案+'退出')

def 启动Windows作业(规格:启动规格, 目标环境:进程环境, 内部:dict|None=None)->受管进程启动:
    '经引导入口启动一个普通目标：标准流直通目标，启动请求与结局走私有文件'
    if 内部 is None:
        内部={}
    调用=运行器启动工具.解析运行器调用()
    标准流=规格.标准流
    入模式=标准流.标准输入
    #先把请求落盘，运行器只从自己的私有定位读它；IGNORE 时给 DEVNULL 让目标读到真正的 EOF
    文件=创建启动文件({'type':'start','cwd':规格.工作目录,'env':目标环境.转字典()})
    环境=运行器环境(Windows运行器选择,调用,文件['requestPath'])
    参数=list(调用)+['--']+list(规格.参数)
    try:
        运行器=Popen(
            参数,
            cwd=os.getcwd(),
            env=环境,
            stdin=DEVNULL if 入模式=='ignore' else PIPE,
            stdout=None if 标准流.标准输出=='inherit' else PIPE,
            stderr=None if 标准流.标准错误=='inherit' else PIPE,
        )
    except BaseException:
        运行器协议工具.清理启动文件(文件)
        raise
    完成=同步事件()
    事实=[None]
    所有者=Windows作业所有者(运行器,文件)

    def 盯():
        '等运行器退出，按它的退出码与结果文件记下目标结局或失败'
        try:
            事实[0]=结算运行器(文件,运行器.wait())
        except BaseException as 错误:
            事实[0]=错误
        完成.set()

    线程(target=盯,daemon=True).start()
    直接=简易空间(done=完成,退出事实=事实,错误=None)
    from .Linux范围 import 受管进程启动
    return 受管进程启动(运行器.stdin,运行器.stdout,运行器.stderr,直接,所有者,None)
