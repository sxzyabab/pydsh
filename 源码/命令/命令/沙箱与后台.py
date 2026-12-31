'沙箱包装、后台任务与任务环适配'
from __future__ import annotations
lazy from typing import TYPE_CHECKING as 仅类型检查
lazy from collections.abc import Callable as 可调用
lazy import queue
lazy import threading
lazy from dataclasses import replace as 替换
lazy from ...模型后端.llm import 异常工具
lazy from ...沙盒.沙盒 import (
    运行器失败工具,
    升级工具,
)
lazy from ...沙盒.沙盒 import 沙箱不可用错误
lazy from .规格 import 隔离事实
lazy from .执行器 import 执行器工具
lazy from .渲染 import 进程沙箱
lazy from ...子进程.子进程 import 一次读取
if 仅类型检查:
    from .执行器 import 本地执行器,后台进程句柄
    from .规格 import 执行规格
    from .渲染 import 进程结果

__all__=[
    '沙箱后台工具','收集沙箱说明','拼接环增量',
]

class 沙箱后台工具:
    '沙箱包装、后台任务结果与进程作业'

    @staticmethod
    def 以沙箱执行(执行器:本地执行器,规格:执行规格,无沙箱执行:可调用)->后台进程句柄:
        '全放开仍盖未拒绝事实。其余模式经执行器.隔离参数表包装 argv'
        政策=规格.沙箱政策
        模式=政策.模式
        if 模式=='danger-full-access':
            def 附上全放开沙箱(结果:进程结果)->进程结果:
                return 替换(结果,沙箱=进程沙箱(模式,False))
            return 执行器工具.装饰句柄结果(无沙箱执行(规格),附上全放开沙箱)
        隔离包装=None

        def 准备隔离参数表()->tuple:
            '包装 argv，并把隔离结果留在外层'
            nonlocal 隔离包装
            隔离包装=执行器.隔离参数表(规格,政策)
            return 隔离包装.参数表

        def 记下拉起进程(进程:后台进程句柄):
            执行器.进程事实[进程]=隔离事实(
                模式,
                隔离包装.强制,
                隔离包装.拒绝签名,
                隔离包装.运行器失败规则,
                隔离包装.参数表[0],
                规格.工作目录,
            )

        def 映射沙箱结果(结果:进程结果)->进程结果:
            if 隔离包装 is None:
                return 替换(结果,沙箱=进程沙箱(模式,False))
            #运行器失败改抛沙箱不可用，命令本身不算失败
            标准误文本=结果.标准错误.文本
            运行器失败=运行器失败工具.分类运行器失败(结果.退出码,标准误文本,隔离包装.运行器失败规则)
            if 运行器失败 is not None:
                raise 沙箱不可用错误(模式,运行器失败.细节)
            return 替换(结果,沙箱=进程沙箱(
                模式,
                运行器失败工具.匹配签名(结果.退出码,标准误文本,隔离包装.拒绝签名),
                隔离包装.强制,
                None,
                True,
            ))

        def 映射沙箱错误(错误:Exception):
            if 隔离包装 is not None and 运行器失败工具.是否运行器派生失败(错误,隔离包装.参数表[0],规格.工作目录):
                raise 沙箱不可用错误(模式,str(错误))
            raise 错误

        return 执行器工具.装饰句柄结果(执行器.按参数表执行(规格,准备隔离参数表,记下拉起进程),映射沙箱结果,映射沙箱错误)

    @staticmethod
    def 盖进程沙箱事实(执行器:本地执行器,进程:后台进程句柄,标准误:str,启动失败:bool,启动错误:object=None):
        '结算前把这次隔离的事实写到进程上'
        事实=执行器.进程事实.pop(进程,None)
        if 事实 is None:
            return
        #启动失败看派生错误，正常退出看运行器失败规则
        if 启动失败:
            运行器失败=运行器失败工具.是否运行器派生失败(启动错误,事实.运行器程序,事实.工作目录)
        else:
            运行器失败=运行器失败工具.分类运行器失败(进程.退出码,标准误,事实.运行器失败规则) is not None
        #运行器没起来时 denied 保持假；runnerFailed 只在那时为真
        进程.沙箱=进程沙箱(
            事实.模式,
            (not 运行器失败) and 运行器失败工具.匹配签名(进程.退出码,标准误,事实.拒绝签名),
            事实.强制,
            True if 运行器失败 else None,
        )

    @staticmethod
    def 收成进程结果(进程:后台进程句柄,升级模式:list|None=None)->dict:
        '后台进程收成任务结果。非零退出只写在详情里'
        if 升级模式 is None:
            升级模式=[]
        if 进程.状态=='killed':
            信号=进程.信号
            if 信号 is not None:
                状态稿={'status':'killed','detail':'signal: '+str(信号)}
            else:
                状态稿={'status':'killed','detail':'退出前已被杀死'}
        else:
            退出码=进程.退出码
            if 退出码 is None:
                退出码=0
            状态稿={'status':'completed','detail':'exit code: '+str(退出码)}
        说明=收集沙箱说明(进程.沙箱,升级模式)
        if len(说明)==0:
            return 状态稿
        带说明=dict(状态稿)
        带说明['detail']=状态稿['detail']+'; '+' '.join(说明)
        return 带说明

    @staticmethod
    def 构建进程源列表(获取进程:可调用)->list:
        '进程的非消费读取器。进程还没拉起时交空'
        def 创建通道读取(通道:str)->dict:
            def 读取(起始字节:int)->一次读取:
                当前进程=获取进程()
                if 当前进程 is None:
                    return 一次读取('',起始字节,False)
                #通道名是任务环原键 stdout、stderr
                if 通道=='stdout':
                    读取器=当前进程.收集.标准输出
                else:
                    读取器=当前进程.收集.标准误
                return 读取器.自偏移读取(起始字节)
            return {'channel':通道,'read':读取}
        return [创建通道读取('stdout'),创建通道读取('stderr')]

    @staticmethod
    def 创建进程作业(启动:可调用,结局:可调用)->dict:
        '准入通过后才启动。进程结束后把结局放进队列供调用方 get；交回 done 与 cancel'
        进程=None
        完成=queue.Queue()
        已取消=False

        def 失败收尾(错误:object):
            '失败状态放进队列。细节带异常类名与失败阶段，后台任务失败时也能看出是哪一步'
            完成.put({'status':'failed','detail':异常工具.失败摘要(错误)})

        def 放入关闭结局():
            '投影结局后放入队列'
            try:
                结局值=结局(进程)
            except Exception as 错误:
                失败收尾(错误)
                return
            完成.put(结局值)

        try:
            进程=启动()
        except Exception as 错误:
            失败收尾(错误)
        else:
            if 已取消:
                进程.杀死进程()
            def 等待进程结束():
                '旁路线程等到句柄结束，再投影'
                进程.完成.wait()
                事实=进程.完成事实
                if isinstance(事实,BaseException):
                    失败收尾(事实)
                    return
                放入关闭结局()

            threading.Thread(target=等待进程结束,daemon=True).start()#不挡住启动方

        def 取消(原因:object=None):
            '终止已启动的进程；重复取消为空操作'
            nonlocal 已取消
            if 已取消:
                return
            已取消=True
            if 进程 is not None:
                进程.杀死进程()

        return {'done':完成,'cancel':取消}

def 收集沙箱说明(沙箱:进程沙箱|None,升级模式:list|None=None)->list:
    '运行器没跑起来，或一次拒绝。句子给模型看'
    if 升级模式 is None:
        升级模式=[]
    if 沙箱 is None:
        return []
    if 沙箱.运行器失败 is True:
        return ['[sandbox: 沙箱运行器自身在 '+str(沙箱.模式)+' 模式下失败 —— 命令没有运行；这是沙箱问题，不是命令失败]']
    if 沙箱.已拒绝 is True:
        说明=[升级工具.沙箱拒绝标记(沙箱.模式)]
        if len(升级模式)>0:
            说明.append(升级工具.升级提示标记('command'))
        return 说明
    return []

def 拼接环增量(分块列表:list)->str:
    '先标准输出，再整段标准错误'
    标准输出拼接=''.join(分块['text'] for 分块 in 分块列表 if 分块.get('channel')!='stderr')
    标准误拼接=''.join(分块['text'] for 分块 in 分块列表 if 分块.get('channel')=='stderr')
    分隔='\n' if len(标准输出拼接)>0 and not 标准输出拼接.endswith('\n') else ''
    return 标准输出拼接+(分隔+'[stderr]\n'+标准误拼接 if len(标准误拼接)>0 else '')
