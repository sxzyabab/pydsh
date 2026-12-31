'''浏览器安全的帧转发取值：通道身份与状态、视口、帧元数据，以及 frameForwarding 远程服务。'''
from __future__ import annotations
lazy from dataclasses import dataclass as 数据类

__all__=[
    '帧接收标识','帧连接标识','帧视口','帧元数据','帧转发能力','通道关闭原因',
    '通道状态','帧失败来源','通道快照','帧转发事件','视口结果',
]

帧接收标识=str#宿主签发的一条接收通道身份，通道关闭前有效
帧连接标识=int#通道的 producer 连接身份

通道关闭原因=('closed','lost','failed')
帧失败来源=('producer','presentation')


@数据类(frozen=True)
class 帧视口:
    '一个视口版本；其他版本的帧会被丢弃'
    版本:int
    宽:int
    高:int
    设备缩放:float
    可见:bool

    def 转字典(自身)->dict:
        '写成线协议字典'
        return {
            'version':自身.版本,'width':自身.宽,'height':自身.高,
            'deviceScaleFactor':自身.设备缩放,'visible':自身.可见,
        }


@数据类(frozen=True)
class 帧元数据:
    '一次已交付帧的身份，随共享纹理元数据带出'
    接收标识:str
    连接标识:int
    请求标识:str
    帧标识:int
    代次:int
    修订:int
    宽:int
    高:int


@数据类(frozen=True)
class 帧转发能力:
    '''运行中宿主的原生帧支持。

    reason 只为诊断解释 supported:false，取值是开放集合，消费方只按 supported 分支。'''
    支持:bool
    原因:str|None=None

    def 转字典(自身)->dict:
        '写成线协议字典。没有原因时省略该键'
        结果={'supported':自身.支持}
        if 自身.原因 is not None:
            结果['reason']=自身.原因
        return 结果


@数据类(frozen=True)
class 通道状态:
    '''一条通道的 producer 状态。

    idle 还没有 producer 连上；connected 由该连接服务；closed 是终态并带原因。'''
    状态:str
    连接标识:int|None=None
    视口版本:int|None=None
    原因:str|None=None
    说明:str|None=None

    def 转字典(自身)->dict:
        '写成线协议字典'
        if 自身.状态=='idle':
            return {'state':'idle'}
        if 自身.状态=='connected':
            结果={'state':'connected','connectionId':自身.连接标识}
            if 自身.视口版本 is not None:
                结果['viewportVersion']=自身.视口版本
            return 结果
        return {'state':'closed','cause':自身.原因,'reason':自身.说明}


@数据类(frozen=True)
class 通道快照:
    '一条通道的状态，加上发布它时的宿主序号'
    接收标识:str
    序号:int
    通道:通道状态

    def 转字典(自身)->dict:
        '写成线协议字典'
        return {'rx':自身.接收标识,'sequence':自身.序号,'channel':自身.通道.转字典()}


@数据类(frozen=True)
class 帧转发事件:
    'frameForwarding 事件流的条目'
    种类:str#snapshot / state / error
    通道列表:tuple=()
    快照:object=None
    接收标识:str|None=None
    连接标识:int|None=None
    来源:str|None=None
    请求标识:str|None=None
    错误:str|None=None

    def 转字典(自身)->dict:
        '写成线协议字典'
        if 自身.种类=='snapshot':
            return {'kind':'snapshot','channels':[项.转字典() for 项 in 自身.通道列表]}
        if 自身.种类=='state':
            return {'kind':'state',**自身.快照.转字典()}
        结果={
            'kind':'error','rx':自身.接收标识,'connectionId':自身.连接标识,
            'source':自身.来源,'error':自身.错误,
        }
        if 自身.请求标识 is not None:
            结果['requestId']=自身.请求标识
        return 结果


@数据类(frozen=True)
class 视口结果:
    '''一次渲染器视口的结果。

    过期的提交不改动宿主保留的视口，交回它的版本。'''
    已应用:bool
    连接标识:int|None=None
    原因:str|None=None
    当前版本:int|None=None

    def 转字典(自身)->dict:
        '写成线协议字典'
        if 自身.已应用:
            return {'applied':True,'connectionId':自身.连接标识}
        if 自身.原因=='stale-viewport':
            return {'applied':False,'reason':'stale-viewport','currentVersion':自身.当前版本}
        return {'applied':False,'reason':'no-producer'}
