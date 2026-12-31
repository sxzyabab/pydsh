'一次激活的尝试铸造、计划解析、启动、结算与撤回'
from __future__ import annotations
lazy from collections.abc import Callable as 可调用
lazy from .异常 import (
    宿主运行器错误,插件未在运行,运行已旧,方法没有,处理出错,
    运行被拒绝,宿主半失败,原因结果,决议工具,
)
lazy from .门面规则 import 门面上下文工具
lazy from .门面_工具 import 处理登记
lazy from .门面_json import json门面工具
lazy from .沙箱 import 沙箱工具
lazy from .异常 import 动态cordis错误
lazy import threading
lazy from .服务常量 import (
    宿主运行工具,
)
lazy from .注册表 import (
    半边状态,失败诊断,尝试记录,活动运行记录,激活计划,启动槽,
)

__all__=['运行面']

class 运行面:
    '激活流程与尝试簿记'

    def _解析计划(自身,智能体:object,插件标识:object,包标识:object,模式:str,允许附着:bool=False)->激活计划:
        '解析一次激活目标，或给出可操作拒绝'
        #插件或包不在本会话就拒绝
        插件=自身._属下(智能体,插件标识)
        if 插件 is None:
            return 激活计划(False,{
                'ok':False,
                'response':{'ok':False,'reason':'plugin-missing','message':宿主运行工具.缺席插件消息(插件标识)},
            })
        if 包标识 not in 插件.包表:
            return 激活计划(False,{
                'ok':False,
                'response':{
                    'ok':False,
                    'reason':'package-missing',
                    'message':f'插件 "{插件标识}" 没有包 "{包标识}"',
                },
            })
        定义=插件.包表[包标识]
        当前=插件.当前包标识
        #update 不能做第一次启动，也不能重跑当前包
        if 模式=='update' and (当前 is None or 当前==包标识):
            if 当前 is None:
                消息=f'插件 "{插件标识}" 还没有成功版本；请用 mode "run" 启动 "{包标识}"'
            else:
                消息=f'包 "{包标识}" 已是当前版本；请用 mode "run"'
            return 激活计划(False,{'ok':False,'response':{'ok':False,'reason':'invalid-mode','message':消息}})
        #run 不能拿来换成另一个包
        if 模式=='run' and 当前 is not None and 当前!=包标识:
            return 激活计划(False,{
                'ok':False,
                'response':{
                    'ok':False,
                    'reason':'invalid-mode',
                    'message':f'包 "{包标识}" 与当前 "{当前}" 不同；请用 mode "update"',
                },
            })
        #不允许附着时，已经在启动就拒绝
        if not 允许附着 and 插件标识 in 自身._启动中:
            return 激活计划(False,{
                'ok':False,
                'response':{
                    'ok':False,
                    'reason':'transition-in-flight',
                    'message':f'插件 "{插件标识}" 已在启动',
                },
            })
        return 激活计划(True,None,插件,定义,模式)

    def _激活(自身,计划:激活计划,请求标识:object,允许附着:bool,尝试:尝试记录)->dict:
        '同一插件已有一路在启动时，这一路等它做完再拿结果'
        插件标识=计划.插件.插件标识
        #启动表里没有这一插件时，本线程占槽
        with 自身._启动锁:
            在途=自身._启动中[插件标识] if 插件标识 in 自身._启动中 else None
            if 在途 is None:
                在途=启动槽()
                自身._启动中[插件标识]=在途
                本路负责=True
            else:
                本路负责=False
        #别人已在启动：同线程再等会死锁，否则等到那一路写完
        if not 本路负责:
            if 在途.线程==threading.get_ident():
                raise 宿主运行器错误(f'插件 "{插件标识}" 已在本线程启动')
            在途.完成.wait()
            if 在途.有错误:
                raise 在途.错误
            return 在途.结果
        #本线程启动，结果和错误都留给等待方
        try:
            结果=自身._新启(计划,请求标识,允许附着,尝试)
            在途.结果=结果
            return 结果
        except BaseException as 错误:
            在途.错误=错误
            在途.有错误=True
            raise
        finally:
            #唤醒等待方，并只摘掉仍是本槽的记录
            在途.完成.set()
            with 自身._启动锁:
                if 插件标识 in 自身._启动中 and 自身._启动中[插件标识] is 在途:
                    del 自身._启动中[插件标识]

    def _新启(自身,计划:激活计划,请求标识:object,允许附着:bool,尝试:尝试记录)->dict:
        '撤回旧运行并启动新的宿主半'
        插件=计划.插件
        定义=计划.定义
        模式=计划.模式
        运行=插件.运行
        #包和运行标识都没变时只回报缺席服务，不重新求值
        if (
            允许附着
            and 运行 is not None
            and 运行.包标识==定义.包标识
            and 运行.运行标识==尝试.运行标识
        ):
            return {
                'ok':True,
                'pluginId':插件.插件标识,
                'packageId':定义.包标识,
                'pluginRunId':运行.运行标识,
                'waitingFor':宿主运行工具.缺席于(自身.ctx,运行),
                'startedHere':False,
            }
        #先撤掉旧运行，再求值新的宿主半
        if 插件.运行 is not None:
            自身._撤回(插件)
        if 模式=='update' or 插件.当前包标识 is None:
            插件.下一包标识=定义.包标识
        运行=活动运行记录(尝试.运行标识,定义.包标识)
        if 请求标识 is not None:
            运行.为请求启动=请求标识
        if 定义.宿主码 is not None:
            失败=自身._启动宿主(插件,定义.宿主码,运行)
            if 失败 is not None:
                return {'ok':False,**失败}
        插件.运行=运行
        自身.ctx.广播('cordis/dynamic-package',{
            'pluginId':插件.插件标识,
            'packageId':定义.包标识,
            'pluginRunId':运行.运行标识,
            'name':定义.名称,
        })
        缺席=宿主运行工具.缺席于(自身.ctx,运行)
        #没有纤程是 absent，还缺服务是 waiting，否则 running
        if 运行.纤程 is None:
            宿主状态='absent'
        elif len(缺席)==0:
            宿主状态='running'
        else:
            宿主状态='waiting'
        尝试.宿主=半边状态(宿主状态,tuple(缺席))
        #没有客户端半就当场提交，否则等客户端激活
        if 定义.客户端码 is None:
            自身._提交激活(插件,运行)
        else:
            尝试.状态='client-pending'
            尝试.客户端=半边状态('pending',())
        return {
            'ok':True,
            'pluginId':插件.插件标识,
            'packageId':定义.包标识,
            'pluginRunId':运行.运行标识,
            'waitingFor':缺席,
            'startedHere':True,
        }

    def _启动宿主(自身,插件:object,宿主码:str,运行:活动运行记录)->dict|None:
        '求值宿主半并挂到动态组下'
        def 处理(方法:object,函数:object)->可调用:
            '登记 harness.handle'
            if not isinstance(方法,str) or 方法=='':
                raise 宿主运行器错误('harness.handle(method, fn) 需要非空的方法名字符串')
            if not callable(函数):
                raise 宿主运行器错误(f'harness.handle("{方法}") 的第二个参数必须是处理函数')
            def 克隆处理(参数:object)->object:
                '克隆处理结果'
                return json门面工具.克隆json(函数(参数),f'harness.handle("{方法}") result')
            规范化=处理登记(方法,克隆处理)
            运行.处理表[规范化.方法]=规范化.处理
            def 拆除():
                '只摘掉仍是本条的处理函数'
                if 规范化.方法 in 运行.处理表 and 运行.处理表[规范化.方法] is 规范化.处理:
                    del 运行.处理表[规范化.方法]
            运行.拆除表.append(拆除)
            return 拆除
        try:
            沙箱=沙箱工具.创建沙箱(插件.插件标识,{'handle':处理})
            求值=沙箱工具.求值宿主代码(沙箱,宿主码,插件.插件标识,自身._超时毫秒)
            if not 门面上下文工具.是否插件(求值):
                if 求值 is None:
                    raise 宿主运行器错误('宿主半返回了 `undefined` —— 是不是忘了 `return`？')
                raise 宿主运行器错误('宿主半必须返回插件函数，或带 apply(ctx) 的对象')
            def 报告门面失败(错误:object):
                '激活后门面拒绝'
                自身._转向门面失败(插件,运行,'Host',宿主运行工具.错误详情(错误))
            组=自身._需要组()
            组.等待()
            纤程=组.所属上下文.启动插件(门面上下文工具.受护插件(求值,报告门面失败))
            try:
                纤程.等待()
            except Exception as 错误:
                纤程.拆除()
                消息=str(错误)
                if 'already registered' in 消息 or '已经由' in 消息:
                    raise 动态cordis错误(
                        消息+' — 若要替换先前动态包已登记的内容，请先通过运行器或 Cordis 面板停止该包，再运行新版本。'
                    )
                raise
            运行.纤程=纤程
            return None
        except BaseException as 错误:
            for 拆除 in 运行.拆除表[:]:
                拆除()
            运行.拆除表.clear()
            return 宿主运行工具.错误详情(错误)

    def _结算激活(自身,插件:object,决议:object,请求标识:object=None)->dict:
        '按客户端决议提交或回退一次激活'
        决议=决议工具.解析决议(决议)
        if 插件 is None:
            return {'ok':False,'reason':'plugin-missing','message':'动态插件在激活期间被移除'}
        尝试=插件.最近运行
        失败回执=type(决议) is 原因结果
        if 失败回执 or (type(决议) is dict and ('ok' not in 决议 or not 决议['ok'])):
            #拒绝只记审批失败，不撤已经跑着的宿主
            if 失败回执 and type(决议.失败) is 运行被拒绝:
                消息=决议.消息 if 决议.消息!='' else '运行请求被拒绝'
                if 尝试 is not None:
                    尝试.状态='rejected'
                    尝试.错误=自身._诊断(插件,尝试,'approval',消息)
                    尝试.客户端=半边状态('stopped',())
                return {'ok':False,'reason':'rejected','message':消息}
            #其它失败：这次启动出来的运行要撤掉
            运行=插件.运行
            正文=决议.转字典() if 失败回执 else 决议
            拥有运行=(
                运行 is not None
                and 'pluginRunId' in 正文 and 正文['pluginRunId']==运行.运行标识
                and (请求标识 is None or 运行.为请求启动==请求标识)
                and ('startedHere' not in 正文 or 正文['startedHere'] is not False)
            )
            if 拥有运行:
                自身._撤回(插件)
            if 尝试 is not None and ('pluginRunId' not in 正文 or 尝试.运行标识==正文['pluginRunId']):
                阶段='host-apply' if 失败回执 and type(决议.失败) is 宿主半失败 else 'client-apply'
                失败={'message':正文['message'] if 'message' in 正文 else 正文['reason']}
                if 'stack' in 正文:
                    失败['stack']=正文['stack']
                自身._失败尝试(插件,尝试,阶段,失败)
            失败回执={
                'ok':False,
                'reason':正文['reason'],
                'message':正文['message'] if 'message' in 正文 else 正文['reason'],
            }
            if 'stack' in 正文:
                失败回执['stack']=正文['stack']
            return 失败回执
        #成功时把客户端等待写进尝试，再提交为当前包
        运行=插件.运行
        if 运行 is None or 运行.运行标识!=决议['pluginRunId']:
            return {'ok':False,'reason':'client-half-failed','message':f'激活 "{决议["pluginRunId"]}" 已不再活动'}
        if 尝试 is not None and 尝试.运行标识==运行.运行标识:
            等待=决议['waitingFor'] if 'waitingFor' in 决议 else []
            尝试.客户端=半边状态('running' if len(等待)==0 else 'waiting',tuple(等待))
        自身._提交激活(插件,运行)
        运行回执=自身._运行回执(插件,{
            'ok':True,
            'pluginId':插件.插件标识,
            'packageId':运行.包标识,
            'pluginRunId':运行.运行标识,
            'waitingFor':宿主运行工具.缺席于(自身.ctx,运行),
            'startedHere':False,
        })
        if 'waitingFor' in 决议:
            运行回执['clientWaitingFor']=决议['waitingFor']
        return 运行回执

    def _提交激活(自身,插件:object,运行:object):
        '把成功激活写成当前包'
        插件.当前包标识=运行.包标识
        插件.下一包标识=None
        运行.为请求启动=None
        尝试=插件.最近运行
        if 尝试 is not None and 尝试.运行标识==运行.运行标识:
            if 尝试.宿主.状态=='waiting' or 尝试.客户端.状态=='waiting':
                尝试.状态='waiting'
            else:
                尝试.状态='running'
            尝试.审批请求标识=None
            尝试.需要审批=None
            尝试.错误=None

    def _运行回执(自身,插件:object,激活结果:dict)->dict:
        '成功激活的模型回执'
        模式='run'
        if 插件.最近运行 is not None and 插件.最近运行.运行标识==激活结果['pluginRunId']:
            模式=插件.最近运行.模式
        return {
            'ok':True,
            'status':'running',
            'pluginId':插件.插件标识,
            'packageId':激活结果['packageId'],
            'pluginRunId':激活结果['pluginRunId'],
            'waitingFor':激活结果['waitingFor'],
            'currentPackageId':激活结果['packageId'],
            'mode':模式,
        }

    def _创建尝试(自身,计划:激活计划)->尝试记录:
        '铸造一次激活尝试'
        return 尝试记录(
            自身._注册表.铸造运行标识(),
            计划.定义.包标识,
            计划.模式,
            'starting-host',
            半边状态('absent' if 计划.定义.宿主码 is None else 'pending',()),
            半边状态('absent' if 计划.定义.客户端码 is None else 'pending',()),
        )

    def _失败尝试(自身,插件:object,尝试:尝试记录,阶段:str,失败:object):
        '把尝试标为失败并写下诊断'
        尝试.状态='failed'
        尝试.错误=自身._诊断(插件,尝试,阶段,失败)
        消息=失败 if isinstance(失败,str) else 失败['message']
        if 阶段.startswith('host'):
            尝试.宿主=半边状态('failed',(),消息)
        else:
            尝试.客户端=半边状态('failed',(),消息)

    def _诊断(自身,插件:object,尝试:尝试记录,阶段:str,失败:object)->失败诊断:
        '结构化失败诊断'
        if isinstance(失败,str):
            return 失败诊断(阶段,失败,插件.插件标识,尝试.包标识,尝试.运行标识)
        消息=失败['message'] if 'message' in 失败 else str(失败)
        栈=失败['stack'] if 'stack' in 失败 else None
        return 失败诊断(阶段,消息,插件.插件标识,尝试.包标识,尝试.运行标识,栈,失败)

    def _撤回(自身,插件:object):
        '拆除活动运行的处理函数与纤程'
        if 插件.运行 is None:
            return
        运行=插件.运行
        插件.运行=None
        for 拆除 in 运行.拆除表[:]:
            拆除()
        运行.拆除表.clear()
        if 运行.纤程 is not None:
            运行.纤程.拆除()
            运行.纤程.等待()
        自身.ctx.广播('cordis/dynamic-retract',{
            'pluginId':插件.插件标识,
            'packageId':运行.包标识,
            'pluginRunId':运行.运行标识,
        })

    def _属下(自身,智能体:object,插件标识:object)->object:
        '仅当会话拥有该插件时返回记录'
        插件=自身._注册表[插件标识]
        if 插件 is None or 插件.会话标识!=智能体.id:
            return None
        return 插件

    def _需要组(自身)->object:
        '懒创建 cordis-dynamic 组纤程'
        if 自身._组 is None:
            def 应用动态组(上下文:object,配置值:object=None):
                'cordis-dynamic 组的空入口'
                return None
            应用动态组.name='cordis-dynamic'
            自身._组=自身._根上下文.启动插件(应用动态组)
        return 自身._组

    def _取消待决(自身,插件标识:object,消息:str):
        '取消该插件上仍可作答的运行请求'
        请求标识=自身._注册表.待决请求(插件标识)
        if 请求标识 is None:
            return
        待决=自身._注册表.认领请求(请求标识)
        if 待决 is None:
            return
        插件=自身._注册表[插件标识]
        if (
            插件 is not None
            and 插件.最近运行 is not None
            and 插件.最近运行.运行标识==待决.运行标识
        ):
            插件.最近运行.状态='cancelled'
            插件.最近运行.错误=自身._诊断(插件,插件.最近运行,'approval',消息)
            插件.最近运行.审批请求标识=None
            插件.最近运行.需要审批=None
        自身._宣布已结算(请求标识,{'ok':False,'reason':'rejected'},'cancelled')
