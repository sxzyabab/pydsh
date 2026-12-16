'一次激活的尝试铸造、计划解析、启动、结算与撤回'
from .异常 import (
    宿主运行器错误,插件未在运行,运行已旧,方法没有,处理出错,
    运行被拒绝,宿主半失败,原因结果,解析决议,
)
from .门面规则 import 是否插件,规范化处理函数
from .沙箱 import 创建沙箱, 求值宿主代码, 预检代码
from .生命周期 import 启动宿主半
from .服务常量 import (
    动态运行标识, 缺席于, 缺席插件消息, 事件, 启动锁, 取当前线程, 错误详情,
    应用动态组,
)

__all__=['运行面']

class 运行面:
    '激活流程与尝试簿记'

    def _解析计划(自身,智能体,插件标识,包标识,模式,允许附着=False):
        '解析一次激活目标，或给出可操作拒绝'
        #插件或包不在本会话就拒绝
        插件=自身._属下(智能体,插件标识)
        if 插件 is None:
            return {
                'ok':False,
                'response':{'ok':False,'reason':'plugin-missing','message':缺席插件消息(插件标识)},
            }
        定义=插件['packages'].get(包标识)
        if 定义 is None:
            return {
                'ok':False,
                'response':{
                    'ok':False,
                    'reason':'package-missing',
                    'message':f'插件 "{插件标识}" 没有包 "{包标识}"',
                },
            }
        当前=插件['currentPackageId'] if 'currentPackageId' in 插件 else None
        #update 不能做第一次启动，也不能重跑当前包
        if 模式=='update' and (当前 is None or 当前==包标识):
            if 当前 is None:
                消息=f'插件 "{插件标识}" 还没有成功版本；请用 mode "run" 启动 "{包标识}"'
            else:
                消息=f'包 "{包标识}" 已是当前版本；请用 mode "run"'
            return {'ok':False,'response':{'ok':False,'reason':'invalid-mode','message':消息}}
        #run 不能拿来换成另一个包
        if 模式=='run' and 当前 is not None and 当前!=包标识:
            return {
                'ok':False,
                'response':{
                    'ok':False,
                    'reason':'invalid-mode',
                    'message':f'包 "{包标识}" 与当前 "{当前}" 不同；请用 mode "update"',
                },
            }
        #不允许附着时，已经在启动就拒绝
        if not 允许附着 and 插件标识 in 自身._启动中:
            return {
                'ok':False,
                'response':{
                    'ok':False,
                    'reason':'transition-in-flight',
                    'message':f'插件 "{插件标识}" 已在启动',
                },
            }
        return {'ok':True,'plugin':插件,'definition':定义,'mode':模式}

    def _激活(自身,计划,请求标识,允许附着,尝试):
        '同一插件已有一路在启动时，这一路等它做完再拿结果'
        插件标识=计划['plugin']['pluginId']
        #启动表里没有这一插件时，本线程占槽
        with 自身._启动锁:
            在途=自身._启动中.get(插件标识)
            if 在途 is None:
                在途={'完成':事件(),'线程':取当前线程()}
                自身._启动中[插件标识]=在途
                本路负责=True
            else:
                本路负责=False
        #别人已在启动：同线程再等会死锁，否则等到那一路写完
        if not 本路负责:
            if 在途['线程']==取当前线程():
                raise 宿主运行器错误(f'插件 "{插件标识}" 已在本线程启动')
            在途['完成'].wait()
            if '错误' in 在途:
                raise 在途['错误']
            return 在途['结果']
        #本线程启动，结果和错误都留给等待方
        try:
            结果=自身._新启(计划,请求标识,允许附着,尝试)
            在途['结果']=结果
            return 结果
        except BaseException as 错误:
            在途['错误']=错误
            raise
        finally:
            #唤醒等待方，并只摘掉仍是本槽的记录
            在途['完成'].set()
            with 自身._启动锁:
                if 自身._启动中.get(插件标识) is 在途:
                    自身._启动中.pop(插件标识,None)

    def _新启(自身,计划,请求标识,允许附着,尝试):
        '撤回旧运行并启动新的宿主半'
        插件=计划['plugin']
        定义=计划['definition']
        模式=计划['mode']
        运行=插件['run'] if 'run' in 插件 else None
        #包和运行标识都没变时只回报缺席服务，不重新求值
        if (
            允许附着
            and 运行 is not None
            and 运行['packageId']==定义['packageId']
            and 运行['pluginRunId']==尝试['pluginRunId']
        ):
            return {
                'ok':True,
                'pluginId':插件['pluginId'],
                'packageId':定义['packageId'],
                'pluginRunId':运行['pluginRunId'],
                'waitingFor':缺席于(自身.ctx,运行),
                'startedHere':False,
            }
        #先撤掉旧运行，再求值新的宿主半
        if 'run' in 插件:
            自身._撤回(插件)
        if 模式=='update' or 'currentPackageId' not in 插件:
            插件['nextPackageId']=定义['packageId']
        运行={
            'pluginRunId':尝试['pluginRunId'],
            'packageId':定义['packageId'],
            'handlers':{},
            'handlerDisposers':[],
            'reportedRuntimeErrors':set(),
        }
        if 请求标识 is not None:
            运行['startedForRequest']=请求标识
        if 'hostCode' in 定义:
            失败=自身._启动宿主(插件,定义['hostCode'],运行)
            if 失败 is not None:
                return {'ok':False,**失败}
        插件['run']=运行
        自身.ctx.广播('cordis/dynamic-package',{
            'pluginId':插件['pluginId'],
            'packageId':定义['packageId'],
            'pluginRunId':运行['pluginRunId'],
            'name':定义['name'],
        })
        缺席=缺席于(自身.ctx,运行)
        #没有纤程是 absent，还缺服务是 waiting，否则 running
        if 'fiber' not in 运行:
            宿主状态='absent'
        elif len(缺席)==0:
            宿主状态='running'
        else:
            宿主状态='waiting'
        尝试['host']={'status':宿主状态,'waitingFor':缺席}
        #没有客户端半就当场提交，否则等客户端激活
        if 'clientCode' not in 定义:
            自身._提交激活(插件,运行)
        else:
            尝试['status']='client-pending'
            尝试['client']={'status':'pending','waitingFor':[]}
        return {
            'ok':True,
            'pluginId':插件['pluginId'],
            'packageId':定义['packageId'],
            'pluginRunId':运行['pluginRunId'],
            'waitingFor':缺席,
            'startedHere':True,
        }

    def _启动宿主(自身,插件,宿主码,运行):
        '求值宿主半并挂到动态组下'
        def 处理(方法,函数):
            '登记 harness.handle'
            规范化=规范化处理函数(方法,函数)
            运行['handlers'][规范化.方法]=规范化.处理
            def 拆除():
                '只摘掉仍是本条的处理函数'
                if 运行['handlers'].get(规范化.方法) is 规范化.处理:
                    运行['handlers'].pop(规范化.方法,None)
            运行['handlerDisposers'].append(拆除)
            return 拆除
        try:
            沙箱=创建沙箱(插件['pluginId'],{'handle':处理})
            求值=求值宿主代码(沙箱,宿主码,插件['pluginId'],自身._超时毫秒)
            if not 是否插件(求值):
                if 求值 is None:
                    raise 宿主运行器错误('宿主半返回了 `undefined` —— 是不是忘了 `return`？')
                raise 宿主运行器错误('宿主半必须返回插件函数，或带 apply(ctx) 的对象')
            def 报告门面失败(错误):
                '激活后门面拒绝'
                自身._转向门面失败(插件,运行,'Host',错误详情(错误))
            运行['fiber']=启动宿主半(自身._需要组(),求值,报告门面失败)
            return None
        except BaseException as 错误:
            for 拆除 in 运行['handlerDisposers'][:]:
                拆除()
            运行['handlerDisposers'].clear()
            return 错误详情(错误)

    def _结算激活(自身,插件,决议,请求标识=None):
        '按客户端决议提交或回退一次激活'
        决议=解析决议(决议)
        if 插件 is None:
            return {'ok':False,'reason':'plugin-missing','message':'动态插件在激活期间被移除'}
        尝试=插件['latestRun'] if 'latestRun' in 插件 else None
        if not 决议['ok']:
            #拒绝只记审批失败，不撤已经跑着的宿主
            if isinstance(getattr(决议,'失败',None),运行被拒绝):
                消息=决议['message'] if 'message' in 决议 else '运行请求被拒绝'
                if 尝试 is not None:
                    尝试['status']='rejected'
                    尝试['error']=自身._诊断(插件,尝试,'approval',消息)
                    尝试['client']={'status':'stopped','waitingFor':[]}
                return {'ok':False,'reason':'rejected','message':消息}
            #其它失败：这次启动出来的运行要撤掉
            运行=插件['run'] if 'run' in 插件 else None
            拥有运行=(
                运行 is not None
                and 决议.get('pluginRunId')==运行['pluginRunId']
                and (请求标识 is None or 运行.get('startedForRequest')==请求标识)
                and 决议.get('startedHere') is not False
            )
            if 拥有运行:
                自身._撤回(插件)
            if 尝试 is not None and ('pluginRunId' not in 决议 or 尝试['pluginRunId']==决议['pluginRunId']):
                阶段='host-apply' if isinstance(getattr(决议,'失败',None),宿主半失败) else 'client-apply'
                失败={'message':决议['message'] if 'message' in 决议 else 决议['reason']}
                if 'stack' in 决议:
                    失败['stack']=决议['stack']
                自身._失败尝试(插件,尝试,阶段,失败)
            失败回执={
                'ok':False,
                'reason':决议['reason'],
                'message':决议['message'] if 'message' in 决议 else 决议['reason'],
            }
            if 'stack' in 决议:
                失败回执['stack']=决议['stack']
            return 失败回执
        #成功时把客户端等待写进尝试，再提交为当前包
        运行=插件['run'] if 'run' in 插件 else None
        if 运行 is None or 运行['pluginRunId']!=决议['pluginRunId']:
            return {'ok':False,'reason':'client-half-failed','message':f'激活 "{决议["pluginRunId"]}" 已不再活动'}
        if 尝试 is not None and 尝试['pluginRunId']==运行['pluginRunId']:
            等待=决议['waitingFor'] if 'waitingFor' in 决议 else []
            尝试['client']={
                'status':'running' if len(等待)==0 else 'waiting',
                'waitingFor':等待,
            }
        自身._提交激活(插件,运行)
        运行回执=自身._运行回执(插件,{
            'ok':True,
            'pluginId':插件['pluginId'],
            'packageId':运行['packageId'],
            'pluginRunId':运行['pluginRunId'],
            'waitingFor':缺席于(自身.ctx,运行),
            'startedHere':False,
        })
        if 'waitingFor' in 决议:
            运行回执['clientWaitingFor']=决议['waitingFor']
        return 运行回执

    def _提交激活(自身,插件,运行):
        '把成功激活写成当前包'
        插件['currentPackageId']=运行['packageId']
        插件.pop('nextPackageId',None)
        运行.pop('startedForRequest',None)
        尝试=插件['latestRun'] if 'latestRun' in 插件 else None
        if 尝试 is not None and 尝试['pluginRunId']==运行['pluginRunId']:
            if 尝试['host']['status']=='waiting' or 尝试['client']['status']=='waiting':
                尝试['status']='waiting'
            else:
                尝试['status']='running'
            尝试.pop('approvalRequestId',None)
            尝试.pop('requiresApproval',None)
            尝试.pop('error',None)

    def _运行回执(自身,插件,激活结果):
        '成功激活的模型回执'
        模式='run'
        if 'latestRun' in 插件 and 插件['latestRun']['pluginRunId']==激活结果['pluginRunId']:
            模式=插件['latestRun']['mode']
        return {
            'ok':True,
            'status':'running',
            'pluginId':插件['pluginId'],
            'packageId':激活结果['packageId'],
            'pluginRunId':激活结果['pluginRunId'],
            'waitingFor':激活结果['waitingFor'],
            'currentPackageId':激活结果['packageId'],
            'mode':模式,
        }

    def _创建尝试(自身,计划):
        '铸造一次激活尝试'
        return {
            'pluginRunId':动态运行标识(自身._注册表.铸造运行标识()),
            'packageId':计划['definition']['packageId'],
            'mode':计划['mode'],
            'status':'starting-host',
            'host':{
                'status':'absent' if 'hostCode' not in 计划['definition'] else 'pending',
                'waitingFor':[],
            },
            'client':{
                'status':'absent' if 'clientCode' not in 计划['definition'] else 'pending',
                'waitingFor':[],
            },
        }

    def _失败尝试(自身,插件,尝试,阶段,失败):
        '把尝试标为失败并写下诊断'
        尝试['status']='failed'
        尝试['error']=自身._诊断(插件,尝试,阶段,失败)
        if 阶段.startswith('host'):
            尝试['host']={'status':'failed','waitingFor':[],'error':失败['message']}
        else:
            尝试['client']={'status':'failed','waitingFor':[],'error':失败['message']}

    def _诊断(自身,插件,尝试,阶段,失败):
        '结构化失败诊断'
        详情={'message':失败} if isinstance(失败,str) else 失败
        return {
            'phase':阶段,
            **详情,
            'pluginId':插件['pluginId'],
            'packageId':尝试['packageId'],
            'pluginRunId':尝试['pluginRunId'],
        }

    def _撤回(自身,插件):
        '拆除活动运行的处理函数与纤程'
        if 'run' not in 插件:
            return
        运行=插件.pop('run')
        for 拆除 in 运行['handlerDisposers'][:]:
            拆除()
        运行['handlerDisposers'].clear()
        if 'fiber' in 运行:
            运行['fiber'].拆除()
            运行['fiber'].等待()
        自身.ctx.广播('cordis/dynamic-retract',{
            'pluginId':插件['pluginId'],
            'packageId':运行['packageId'],
            'pluginRunId':运行['pluginRunId'],
        })

    def _属下(自身,智能体,插件标识):
        '仅当会话拥有该插件时返回记录'
        插件=自身._注册表.获取(插件标识)
        if 插件 is None or 插件['sessionId']!=智能体.id:
            return None
        return 插件

    def _需要组(自身):
        '懒创建 cordis-dynamic 组纤程'
        if 自身._组 is None:
            自身._组=自身._根上下文.启动插件(应用动态组)
        return 自身._组

    def _取消待决(自身,插件标识,消息):
        '取消该插件上仍可作答的运行请求'
        请求标识=自身._注册表.待决请求(插件标识)
        if 请求标识 is None:
            return
        待决=自身._注册表.认领请求(请求标识)
        if 待决 is None:
            return
        插件=自身._注册表.获取(插件标识)
        if (
            插件 is not None
            and 'latestRun' in 插件
            and 插件['latestRun']['pluginRunId']==待决['pluginRunId']
        ):
            插件['latestRun']['status']='cancelled'
            插件['latestRun']['error']=自身._诊断(插件,插件['latestRun'],'approval',消息)
            插件['latestRun'].pop('approvalRequestId',None)
            插件['latestRun'].pop('requiresApproval',None)
        自身._宣布已结算(请求标识,{'ok':False,'reason':'rejected'},'cancelled')
