'动态插件的公开面：定义、运行、停止、检视与调用'
from __future__ import annotations
from typing import TYPE_CHECKING as 仅类型检查
import threading
from ...依赖.cordis import 服务
from .异常 import 宿主运行器错误, 原因结果
from .沙箱 import 预检代码
from .巡检注册表 import 巡检注册表服务
from .服务常量 import (
    包名, 配置, 前缀模式, 缺省超时毫秒, 缺席插件消息, 克隆尝试,
    动态插件标识, 动态包标识, 动态运行标识, 应用动态组, 审批请求标识,
)
from .服务运行 import 运行面
from .服务转向 import 转向面
from .注册表 import (
    动态cordis注册表,插件包元,活动运行,最近运行,插件清单行,
    插件包定义,插件记录,待审批请求,半边状态,渲染失败记录,
)
if 仅类型检查:
    from ...依赖.cordis import 上下文

__all__=[
    '包名','配置','宿主运行器错误','动态cordis运行器','巡检注册表服务',
    '动态插件标识','动态包标识','动态运行标识','审批请求标识',
]

class 动态cordis运行器(运行面, 转向面, 服务):
    '动态插件注册表与宿主半生命周期'
    依赖=['tools']
    可选依赖=['agents']#缺 agents 只记日志
    Config=配置

    def __init__(自身,上下文:上下文,配置值:dict|None=None):
        '登记 dynamicCordisRunner'
        super().__init__(上下文,'dynamicCordisRunner')
        if 配置值 is None:
            配置值={}
        自身._根上下文=上下文
        自身._超时毫秒=配置值['vmTimeoutMs'] if 'vmTimeoutMs' in 配置值 else 缺省超时毫秒
        自身._注册表=动态cordis注册表()
        自身._巡检=巡检注册表服务(上下文)
        自身._启动中={}#在途结果槽
        自身._启动锁=threading.Lock()
        自身._组=None

    def 定义(自身,请求:dict)->dict:
        '登记新插件的第一包，或给已有插件追加一包'
        #名字、用途和至少半边代码先过，有源码就预检
        名称值=请求['name'].strip()
        用途=请求['purpose'].strip()
        if 名称值=='':
            raise 宿主运行器错误('cordis_define 需要非空的 `name`')
        if 用途=='':
            raise 宿主运行器错误('cordis_define 需要非空的 `purpose`')
        代码=请求['code']
        宿主码=代码['host'] if 'host' in 代码 else None
        客户端码=代码['client'] if 'client' in 代码 else None
        if 宿主码 is None and 客户端码 is None:
            raise 宿主运行器错误('cordis_define 需要 `code.host`、`code.client`，或两者都要')
        if 宿主码 is not None:
            预检代码(宿主码,'code.host')
        if 客户端码 is not None:
            预检代码(客户端码,'code.client')
        #new 铸造插件；否则必须是本会话已有的插件
        插件选择=请求['plugin']
        if 插件选择['kind']=='new':
            前缀=插件选择['idPrefix'].strip()
            if 前缀模式.match(前缀) is None:
                raise 宿主运行器错误('cordis_define 的 `plugin.idPrefix` 必须是 3–6 个小写英文字母')
            插件标识=动态插件标识(自身._注册表.铸造插件标识(前缀))
            插件=插件记录(插件标识,请求['sessionId'])
            自身._注册表[插件.插件标识]=插件
        else:
            找到=自身._注册表[插件选择['pluginId']]
            if 找到 is None or 找到.会话标识!=请求['sessionId']:
                raise 宿主运行器错误(缺席插件消息(插件选择['pluginId']))
            插件=找到
        #这一包不可变，挂进插件的包表
        包标识=动态包标识(自身._注册表.铸造包标识())
        定义=插件包定义(包标识,名称值,用途,宿主码,客户端码)
        插件.包表[包标识]=定义
        return {
            'pluginId':插件.插件标识,
            'packageId':包标识,
            'name':名称值,
            'purpose':用途,
            'hasHostHalf':定义.宿主码 is not None,
            'hasClientHalf':定义.客户端码 is not None,
        }

    def 取消定义(自身,智能体:object,插件标识:object)->dict:
        '移除插件、其活动运行与全部不可变包'
        插件=自身._属下(智能体,插件标识)
        if 插件 is None:
            return {'ok':False,'reason':'plugin-missing','message':缺席插件消息(插件标识)}
        曾在运行=插件.运行 is not None
        自身._取消待决(插件标识,f'动态插件 "{插件标识}" 在审批前被移除')
        if 插件.运行 is not None:
            自身._撤回(插件)
        del 自身._注册表[插件标识]
        return {'ok':True,'wasRunning':曾在运行}

    def 从面板取消定义(自身,智能体:object,插件标识:object)->dict:
        '面板移除插件，并把状态变化注入模型下一步'
        结果=自身.取消定义(智能体,插件标识)
        if 结果['ok']:
            自身._注入用户上下文(
                智能体,
                f'用户移除了 Cordis 插件 {插件标识} 及其全部包。该插件已不存在。',
            )
        return 结果

    def 运行(自身,智能体:object,插件标识:object,包标识:object,模式:str,信号:object=None)->dict:
        '模型工具调用的启动或更新；未授权的客户端包等待审批'
        #计划不成立，或已有待决请求，就把原因直接交回
        计划=自身._解析计划(智能体,插件标识,包标识,模式)
        if not 计划.成功:
            return 计划.回执['response']
        if 自身._注册表.待决请求(插件标识) is not None:
            return {
                'ok':False,
                'reason':'transition-in-flight',
                'message':f'动态插件 "{插件标识}" 已有待决运行请求',
            }
        尝试=自身._创建尝试(计划)
        计划.插件.下一包标识=包标识
        计划.插件.最近运行=尝试
        #没有客户端半就在这次调用里激活宿主
        if 计划.定义.客户端码 is None:
            激活结果=自身._激活(计划,None,False,尝试)
            if 激活结果['ok']:
                return 自身._运行回执(计划.插件,激活结果)
            自身._失败尝试(计划.插件,尝试,'host-load',激活结果)
            return {**激活结果,'reason':'host-half-failed'}
        #有客户端半则武装审批请求，并广播 cordis/request-run
        请求标识=审批请求标识(自身._注册表.铸造审批标识())
        需要审批=(
            not 计划.插件.已批后续版本
            and 包标识 not in 计划.插件.已批客户端包
        )
        尝试.审批请求标识=请求标识
        尝试.需要审批=需要审批
        尝试.状态='awaiting-approval' if 需要审批 else 'starting-host'
        自身._注册表.武装请求(请求标识,待审批请求(
            智能体.id,插件标识,包标识,尝试.运行标识,模式,需要审批,
        ))
        自身.ctx.广播('cordis/request-run',{
            'requestId':请求标识,
            'agentId':智能体.id,
            'pluginId':插件标识,
            'packageId':包标识,
            'mode':模式,
            'name':计划.定义.名称,
            'purpose':计划.定义.用途,
            'requiresApproval':需要审批,
        })
        启动回执={
            'ok':True,
            'status':'awaiting-approval' if 需要审批 else 'starting',
            'pluginId':插件标识,
            'packageId':包标识,
            'pluginRunId':尝试.运行标识,
            'mode':模式,
            'waitingFor':[],
            'nextPackageId':包标识,
        }
        if 计划.插件.当前包标识 is not None:
            启动回执['currentPackageId']=计划.插件.当前包标识
        return 启动回执

    def 执行宿主半(自身,智能体:object,插件标识:object,包标识:object,模式:str,请求标识:object,批准后续版本:bool)->dict:
        '为已批准请求或面板手势启动宿主代码'
        #带请求标识时，待决记录必须对上插件、包、模式和最近一次运行
        计划=自身._解析计划(智能体,插件标识,包标识,模式,请求标识 is None)
        if not 计划.成功:
            return {'ok':False,'message':计划.回执['response']['message']}
        if 请求标识 is not None:
            待决=自身._注册表.窥视请求(请求标识)
            if (
                待决 is None
                or 待决.插件标识!=插件标识
                or 待决.包标识!=包标识
                or 待决.模式!=模式
            ):
                return {'ok':False,'message':f'运行请求 "{请求标识}" 未授权 {插件标识}/{包标识}'}
            最近=计划.插件.最近运行
            期望='awaiting-approval' if 待决.需要审批 else 'starting-host'
            if (
                最近 is None
                or 最近.运行标识!=待决.运行标识
                or (最近.状态!=期望 and not (
                    not 待决.需要审批 and 最近.状态=='client-pending'
                ))
            ):
                return {'ok':False,'message':f'运行请求 "{请求标识}" 已不再对应该 {插件标识} 的最近一次运行'}
            尝试=最近
            if 待决.需要审批:
                计划.插件.已批客户端包.add(包标识)
                if 批准后续版本:
                    计划.插件.已批后续版本=True
        #没有请求标识的是面板手势：有待决就拒绝，否则复用或新建尝试
        else:
            待决标识=自身._注册表.待决请求(插件标识)
            if 待决标识 is not None:
                return {'ok':False,'message':f'动态插件 "{插件标识}" 有待决运行请求 {待决标识}'}
            运行=计划.插件.运行
            最近=计划.插件.最近运行
            if 运行 is not None and 运行.包标识==包标识 and 最近 is not None and 最近.运行标识==运行.运行标识:
                尝试=最近
            else:
                尝试=自身._创建尝试(计划)
                计划.插件.下一包标识=包标识
                计划.插件.最近运行=尝试
            if 计划.定义.客户端码 is not None:
                计划.插件.已批客户端包.add(包标识)
        #运行标识相同才算附着在当前运行上
        运行=计划.插件.运行
        附着=运行 is not None and 尝试.运行标识==运行.运行标识
        if not 附着:
            尝试.状态='starting-host'
            if 尝试.宿主.状态!='absent':
                尝试.宿主=半边状态('pending',())
        激活结果=自身._激活(计划,请求标识,附着,尝试)
        if not 激活结果['ok']:
            自身._失败尝试(计划.插件,尝试,'host-load',激活结果)
        return 激活结果

    def 获取客户端代码(自身,智能体:object,插件标识:object,运行标识:object)->dict:
        '读取精确活动运行的客户端源码'
        插件=自身._属下(智能体,插件标识)
        if 插件 is None:
            raise 宿主运行器错误(缺席插件消息(插件标识))
        if 插件.运行 is None or 插件.运行.运行标识!=运行标识:
            raise 宿主运行器错误(f'动态插件 "{插件标识}" 没有在运行激活 "{运行标识}"')
        运行=插件.运行
        定义=插件.包表[运行.包标识] if 运行.包标识 in 插件.包表 else None
        if 定义 is None or 定义.客户端码 is None:
            raise 宿主运行器错误(f'包 "{运行.包标识}" 没有客户端半')
        return {
            'code':定义.客户端码,
            'name':定义.名称,
            'pluginId':插件标识,
            'packageId':运行.包标识,
            'pluginRunId':运行标识,
        }

    def 结算请求运行(自身,请求标识:object,决议:dict)->dict:
        '结算一次模型驱动的客户端激活请求'
        待决=自身._注册表.窥视请求(请求标识)
        if 待决 is None:
            return {'accepted':False}
        插件=自身._注册表[待决.插件标识]
        运行=插件.运行 if 插件 is not None else None
        if 决议['ok'] and (运行 is None or 运行.运行标识!=决议['pluginRunId']):
            return {'accepted':False}
        if (
            not 决议['ok']
            and 'pluginRunId' in 决议
            and (运行 is None or 运行.运行标识!=决议['pluginRunId'])
        ):
            return {'accepted':False}
        自身._注册表.认领请求(请求标识)
        结算结果=自身._结算激活(插件,决议,请求标识)
        自身._宣布已结算(请求标识,决议,None if 待决.需要审批 else 'completed')
        自身._转向运行结局(待决,结算结果)
        return {'accepted':True}

    def 落定用户运行(自身,智能体:object,插件标识:object,决议:object)->dict:
        '面板运行在本页加载或失败客户端半之后落定'
        插件=自身._属下(智能体,插件标识)
        if 插件 is None:
            return {'ok':False,'reason':'plugin-missing','message':缺席插件消息(插件标识)}
        结算结果=自身._结算激活(插件,决议)
        自身._注入用户运行结局(智能体,插件标识,结算结果)
        return 结算结果

    def 停止(自身,智能体:object,插件标识:object)->dict:
        '停止活动运行，保留全部包版本'
        插件=自身._属下(智能体,插件标识)
        if 插件 is None:
            return {'ok':False,'reason':'plugin-missing','message':缺席插件消息(插件标识)}
        待决=自身._注册表.待决请求(插件标识)
        if 插件.运行 is None and 待决 is None:
            from .异常 import 插件未在运行
            return 原因结果(插件未在运行(f'动态插件 "{插件标识}" 未在运行')).转字典()
        if 待决 is not None:
            自身._取消待决(插件标识,f'动态插件 "{插件标识}" 在审批前被停止')
        if 插件.运行 is not None:
            自身._撤回(插件)
        if 插件.最近运行 is not None:
            插件.最近运行.状态='stopped'
            if 插件.最近运行.宿主.状态!='absent':
                插件.最近运行.宿主=半边状态('stopped',())
            if 插件.最近运行.客户端.状态!='absent':
                插件.最近运行.客户端=半边状态('stopped',())
        return {'ok':True}

    def 从面板停止(自身,智能体:object,插件标识:object)->dict:
        '面板停止插件，并把状态变化注入模型下一步'
        结果=自身.停止(智能体,插件标识)
        if not 结果['ok']:
            return 结果
        插件=自身._属下(智能体,插件标识)
        当前=插件.当前包标识 if 插件 is not None and 插件.当前包标识 is not None else 'none'
        自身._注入用户上下文(
            智能体,
            f'用户停止了 Cordis 插件 {插件标识}。其包定义仍在；currentPackageId 是 {当前}。',
        )
        return 结果

    def 同步巡检清单(自身,提供方列表:list):
        '替换客户端巡检提供方目录的宿主镜像'
        自身._巡检.同步客户端清单(提供方列表)
        return None

    def 结算巡检查询(自身,智能体:object,请求标识:object,决议:dict)->dict:
        '用现场结果认领一次待决客户端巡检查询'
        return 自身._巡检.结算客户端查询(智能体,请求标识,决议)

    def 盘点(自身)->tuple:
        '全进程存货，一行一个稳定插件'
        行列表=[]
        for 插件 in 自身._注册表:
            包列表=[]
            for 定义 in 插件.包表.values():
                包列表.append(插件包元(
                    定义.包标识,定义.名称,定义.用途,
                    定义.宿主码 is not None,定义.客户端码 is not None,
                ))
            活动=None
            if 插件.运行 is not None:
                活动=活动运行(插件.运行.运行标识,插件.运行.包标识)
            最近=None
            if 插件.最近运行 is not None:
                尝试=插件.最近运行
                错误消息=None
                错误阶段=None
                if 尝试.错误 is not None:
                    错误消息=尝试.错误.消息
                    错误阶段=尝试.错误.阶段
                最近=最近运行(
                    尝试.运行标识,尝试.包标识,尝试.状态,
                    尝试.审批请求标识,错误消息,错误阶段,
                )
            行列表.append(插件清单行(
                插件.插件标识,插件.会话标识,tuple(包列表),
                插件.当前包标识,插件.下一包标识,活动,最近,
            ))
        return tuple(行列表)

    def 快照(自身,智能体:object)->list:
        '读一个会话的宿主侧状态，供巡检与结果渲染'
        行列表=[]
        for 插件 in 自身._注册表.会话下(智能体.id):
            插件行={
                'pluginId':插件.插件标识,
                'packages':[{
                    'packageId':定义.包标识,
                    'name':定义.名称,
                    'purpose':定义.用途,
                    'hasHostHalf':定义.宿主码 is not None,
                    'hasClientHalf':定义.客户端码 is not None,
                } for 定义 in 插件.包表.values()],
            }
            if 插件.当前包标识 is not None:
                插件行['currentPackageId']=插件.当前包标识
            if 插件.下一包标识 is not None:
                插件行['nextPackageId']=插件.下一包标识
            if 插件.运行 is not None:
                活动={
                    'pluginRunId':插件.运行.运行标识,
                    'packageId':插件.运行.包标识,
                    'handlers':list(插件.运行.处理表),
                }
                if 插件.运行.纤程 is not None:
                    活动['fiber']=插件.运行.纤程
                if 插件.运行.渲染失败 is not None:
                    活动['renderFailure']=插件.运行.渲染失败.转字典()
                插件行['activeRun']=活动
            if 插件.最近运行 is not None:
                插件行['latestRun']=克隆尝试(插件.最近运行)
            行列表.append(插件行)
        return 行列表

    def 引用(自身,智能体:object,插件标识:object)->dict|None:
        '显式 `@pluginId` 手势的无源码上下文'
        插件=自身._属下(智能体,插件标识)
        if 插件 is None:
            return None
        #优先下一包，其次当前包，否则用最后登记的包
        if 插件.下一包标识 is not None:
            包标识=插件.下一包标识
        elif 插件.当前包标识 is not None:
            包标识=插件.当前包标识
        else:
            键列表=list(插件.包表)
            包标识=键列表[-1] if len(键列表)>0 else None
        if 包标识 is None:
            return None
        定义=插件.包表[包标识] if 包标识 in 插件.包表 else None
        if 定义 is None:
            return None
        引用视图={
            'pluginId':插件标识,
            'packageId':包标识,
            'name':定义.名称,
            'purpose':定义.用途,
        }
        if 插件.当前包标识 is not None:
            引用视图['currentPackageId']=插件.当前包标识
        if 插件.下一包标识 is not None:
            引用视图['nextPackageId']=插件.下一包标识
        if 插件.运行 is not None:
            引用视图['activeRun']={
                'pluginRunId':插件.运行.运行标识,
                'packageId':插件.运行.包标识,
            }
        if 插件.最近运行 is not None:
            引用视图['latestRun']=克隆尝试(插件.最近运行)
        return 引用视图

    def 列出插件(自身,智能体:object)->list:
        '一个会话拥有的无源码插件摘要，按创建顺序'
        return [自身.检视插件(智能体,插件.插件标识) for 插件 in 自身._注册表.会话下(智能体.id)]

    def 检视插件(自身,智能体:object,插件标识:object)->dict:
        '检视一个插件，不返回包源码'
        插件=自身._属下(智能体,插件标识)
        if 插件 is None:
            raise 宿主运行器错误(缺席插件消息(插件标识))
        引用=自身.引用(智能体,插件标识)
        if 引用 is None:
            raise 宿主运行器错误(f'动态插件 "{插件标识}" 没有包')
        return {
            **引用,
            'packages':[{
                'packageId':定义.包标识,
                'name':定义.名称,
                'purpose':定义.用途,
                'hasHostHalf':定义.宿主码 is not None,
                'hasClientHalf':定义.客户端码 is not None,
            } for 定义 in 插件.包表.values()],
        }

    def 检视包(自身,智能体:object,插件标识:object,包标识:object)->dict:
        '读取一个不可变包及其宿主/客户端源码'
        插件=自身._属下(智能体,插件标识)
        if 插件 is None:
            raise 宿主运行器错误(缺席插件消息(插件标识))
        定义=插件.包表[包标识] if 包标识 in 插件.包表 else None
        if 定义 is None:
            raise 宿主运行器错误(f'动态包 "{包标识}" 在插件 "{插件标识}" 上不存在')
        代码={}
        if 定义.宿主码 is not None:
            代码['host']=定义.宿主码
        if 定义.客户端码 is not None:
            代码['client']=定义.客户端码
        包视图={
            'pluginId':插件标识,
            'packageId':包标识,
            'name':定义.名称,
            'purpose':定义.用途,
            'code':代码,
        }
        if 插件.当前包标识 is not None:
            包视图['currentPackageId']=插件.当前包标识
        if 插件.下一包标识 is not None:
            包视图['nextPackageId']=插件.下一包标识
        if 插件.运行 is not None:
            包视图['activeRun']={
                'pluginRunId':插件.运行.运行标识,
                'packageId':插件.运行.包标识,
            }
        if 插件.最近运行 is not None:
            包视图['latestRun']=克隆尝试(插件.最近运行)
        return 包视图

    def 报告渲染失败(自身,智能体:object,插件标识:object,运行标识:object,失败:dict):
        '记录精确活动运行的加载后渲染失败'
        插件=自身._属下(智能体,插件标识)
        if 插件 is not None and 插件.运行 is not None and 插件.运行.运行标识==运行标识:
            运行=插件.运行
            定义=插件.包表[插件.运行.包标识] if 插件.运行.包标识 in 插件.包表 else None
            应当转向=运行.渲染失败 is None
            运行.渲染失败=渲染失败记录(
                失败['slot'] if 'slot' in 失败 else '',
                失败['message'] if 'message' in 失败 else '',
                失败['abdicated'] is True if 'abdicated' in 失败 else False,
                失败,
            )
            尝试=插件.最近运行
            if 尝试 is not None and 尝试.运行标识==运行标识:
                尝试.错误=自身._诊断(插件,尝试,'client-render',失败)
                尝试.客户端=半边状态('failed',尝试.客户端.等待,失败['message'])
                尝试.状态='failed'
            if 定义 is not None and 应当转向:
                自身._转向渲染失败(智能体,插件,定义,运行标识,失败)
        return None

    def 报告客户端门面失败(自身,智能体:object,插件标识:object,运行标识:object,失败:dict):
        '报告包完成激活后的客户端门面拒绝'
        插件=自身._属下(智能体,插件标识)
        if 插件 is not None and 插件.运行 is not None and 插件.运行.运行标识==运行标识:
            自身._转向门面失败(插件,插件.运行,'Client',失败)
        return None

    def 调用(自身,插件标识:object,运行标识:object,方法:str,参数:object)->dict:
        '调用活动宿主方法，拒绝陈旧客户端运行'
        插件=自身._注册表[插件标识]
        if 插件 is None or 插件.运行 is None:
            from .异常 import 插件未在运行
            return 原因结果(插件未在运行(f'动态插件 "{插件标识}" 未在运行'),'code').转字典()
        运行=插件.运行
        if 运行.运行标识!=运行标识:
            from .异常 import 运行已旧
            return 原因结果(运行已旧(f'激活 "{运行标识}" 已不再活动'),'code').转字典()
        处理=运行.处理表[方法] if 方法 in 运行.处理表 else None
        if 处理 is None:
            from .异常 import 方法没有
            return 原因结果(方法没有(f'动态插件 "{插件标识}" 没有登记宿主方法 "{方法}"'),'code').转字典()
        try:
            return {'ok':True,'value':处理(参数)}
        except BaseException as 错误:
            from .服务常量 import 错误详情
            from .异常 import 处理出错
            失败=错误详情(错误)
            自身._转向宿主处理失败(插件,运行,方法,失败)
            return 原因结果(处理出错(失败),'code').转字典()

default=动态cordis运行器
