'授权能力缝（`ctx.authorization`）服务定义'
from __future__ import annotations
lazy from collections.abc import Callable as 可调用
lazy from dataclasses import dataclass as 数据类
lazy from typing import TYPE_CHECKING as 仅类型检查
lazy from ...依赖.cordis import 服务
lazy from ...依赖.工具 import 获取内部数据
lazy from ...模型后端.llm import 不变量错误
lazy from . import 异常
lazy from .异常 import 授权错误
if 仅类型检查:
    from ...依赖.cordis import 上下文

@数据类(frozen=True)
class 提交观察:
    '这次授权尝试里有没有提交过凭证记录'
    已提交:bool

@数据类(frozen=True)
class 授权方法:
    '流程提供的一种授权方法'
    标识:str
    标签:str

@数据类(frozen=True)
class 授权流程:
    '一条已登记的授权流程。执行收一个授权会话'
    流程键:str
    标签:str
    方法:tuple
    执行:object

@数据类(frozen=True)
class 授权请求:
    '一次授权尝试的请求。方法或交互缺席时是 None'
    流程键:str
    方法:str|None=None
    交互:object=None

@数据类(frozen=True)
class 授权会话:
    '一次授权尝试交给流程的会话：选定的方法和提交、通知、提示三个回调'
    方法:str
    提交:object
    通知:object
    提示:object

@数据类(frozen=True)
class 授权条目:
    '一条已登记流程的公开条目'
    流程键:object
    标签:object
    方法:object
    进行中:bool

@数据类(frozen=True)
class 授权结果:
    '一次授权尝试的结算'
    状态:str

__all__=[#仅中文公开名
    '提交观察','授权方法','授权流程','授权请求','授权会话','授权条目','授权结果',
    '授权错误','授权服务',
]

class 授权服务(服务):
    '每个凭证键同时只允许一次授权尝试'
    依赖=['credentials']

    def __init__(自身,上下文:上下文):
        '登记为 ctx.authorization'
        super().__init__(上下文,'authorization')
        自身.流程表={}
        自身.运行表={}

    def 注册流程(自身,流程:授权流程)->可调用:
        """同一键只能有一个流程；返回拆除器。
        流程是授权流程对象"""
        def 装寿命()->可调用:
            '登记流程，离开时卸下'
            键=流程.流程键
            if 键 in 自身.流程表:
                raise 授权错误(f'授权流程 "{键}" 已经登记')
            自身.流程表[键]=流程
            def 拆():
                '卸下这个流程'
                自身.流程表.pop(键,None)
            return 拆
        return 自身.ctx.副作用(装寿命,'authorization.registerFlow()')

    def 列举(自身)->list:
        '按注册顺序返回公开条目'
        return [自身.条目(流程) for 流程 in 自身.流程表.values()]

    def 描述(自身,键:str)->授权条目|None:
        '未知键返回 None'
        流程=自身.流程表[键] if 键 in 自身.流程表 else None
        if 流程 is None:
            return None
        return 自身.条目(流程)

    def 条目(自身,流程:授权流程)->授权条目:
        '附带 inFlight 标记的公开条目'
        键=流程.流程键
        return 授权条目(键,流程.标签,流程.方法,键 in 自身.运行表)

    def 开始(自身,请求:授权请求)->授权结果:
        """成功返回授权结果。
        请求是授权请求对象"""
        #查出流程并选定方法；没有流程、方法不对或已经在飞就拒绝
        键=请求.流程键
        流程=自身.流程表[键] if 键 in 自身.流程表 else None
        if 流程 is None:
            raise 授权错误(f'没有为 "{键}" 登记授权流程')
        方法=请求.方法
        if 方法 is None:
            方法=流程.方法[0].标识
        有方法=False
        for 候选 in 流程.方法:
            if 候选.标识==方法:
                有方法=True
                break
        if not 有方法:
            raise 授权错误(f'授权流程 "{键}" 没有方法 "{方法}"')
        if 键 in 自身.运行表:
            raise 授权错误(f'授权尝试 "{键}" 已经在进行')
        #占槽跑尝试。无论成败都释放槽并按结果结算
        自身.运行表[键]=True
        结算='failed'
        try:
            结果=自身.尝试(流程,方法,请求.交互)
            结算=结果.状态
            return 结果
        finally:
            自身.运行表.pop(键,None)
            自身.结算(键,结算)

    def 结算(自身,键:str,结算:str):
        '监听器失败记日志；INVARIANT 失败重抛'
        不变量失败=None
        事件总线=获取内部数据(自身.ctx,'属性链')['事件']
        监听器列表=获取内部数据(事件总线,'解析监听器')(事件总线,'emit',['authorization/settled',键,结算])
        for 监听器 in 监听器列表:
            try:
                监听器(键,结算)
            except Exception as 错误:#监听器可抛任意类型，扇出契约未钉死
                if isinstance(错误,不变量错误):
                    if 不变量失败 is None:
                        不变量失败=错误
                    continue
                自身.ctx.日志.警告(f'授权：authorization/settled 的监听器失败，键为 {键}')
                自身.ctx.日志.警告(错误)
        if 不变量失败 is not None:
            raise 不变量失败

    def 尝试(自身,流程:授权流程,方法:str,交互:object)->授权结果:
        """流程必须在本尝试内提交凭证记录。
        流程是授权流程对象"""
        #先听本键有没有提交，再把提交、提示和通知交给流程
        观察=提交观察(False)
        def 记录更新(键:object,*其余:object):
            '记下本键是否在本尝试内提交'
            nonlocal 观察
            if 键==流程.流程键:
                观察=提交观察(True)
        取消监听=自身.ctx.监听('credentials/record-updated',记录更新)
        try:
            def 提示包装(提示:object)->object:
                '把提示交给交互面'
                return 交互.prompt(提示)
            def 通知包装(通知:object):
                '通知失败只记日志'
                try:
                    交互.notify(通知)
                except Exception as 错误:
                    自身.ctx.日志.警告('授权：交互面没能显示通知')
                    自身.ctx.日志.警告(错误)
            def 提交记录(记录:object):
                '本尝试内提交凭证记录'
                def 给出记录(当前:object)->object:
                    '忽略当前，写入本尝试记录'
                    return 记录
                自身.ctx.credentials.修改记录(流程.流程键,给出记录)
            流程.执行(授权会话(方法,提交记录,通知包装,提示包装))
        finally:
            取消监听()
        #结束时没提交，或提交后又删掉，就拒绝
        if not 观察.已提交:
            raise 授权错误(f'授权流程 "{流程.流程键}" 结束时没有提交凭证记录')
        描述=自身.ctx.credentials.描述记录(流程.流程键)
        if not 描述.已配置:
            raise 授权错误(f'授权流程 "{流程.流程键}" 删掉了凭证记录，而不是提交')
        return 授权结果('authorized')

default=授权服务
