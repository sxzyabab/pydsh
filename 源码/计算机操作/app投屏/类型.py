'''浏览器安全的投屏身份与活状态。'''
from __future__ import annotations
lazy from dataclasses import dataclass as 数据类

__all__=[
    '投屏客户端配置','投屏标识','投屏窗口','投屏媒体','投屏覆盖层',
    '投屏失败码','投屏失败','投屏状态','投屏错误码表',
]

投屏失败码=('screen-recording-required','capture-unavailable','capture-failed')
投屏错误码表=投屏失败码+('permission-denied','window-not-found','cancelled','busy','invalid-request','native-error')
投屏标识=str#宿主拥有的投屏身份，投屏结束前有效


@数据类(frozen=True)
class 投屏客户端配置:
    '发布给客户端的订阅时序'
    重连延迟毫秒:int=1000

    def 转字典(自身)->dict:
        '写成线协议字典'
        return {'reconnectDelayMs':自身.重连延迟毫秒}


@数据类(frozen=True)
class 投屏窗口:
    '展示元数据；原生句柄与 producer 凭据留在宿主'
    应用名:str
    标题:str
    宽:int
    高:int

    def 转字典(自身)->dict:
        '写成线协议字典'
        return {'appName':自身.应用名,'title':自身.标题,'width':自身.宽,'height':自身.高}


@数据类(frozen=True)
class 投屏媒体:
    '客户端在哪里找到这次投屏的帧'
    接收标识:str

    def 转字典(自身)->dict:
        '写成线协议字典'
        return {'rx':自身.接收标识}


@数据类(frozen=True)
class 投屏覆盖层:
    '''一条已登记覆盖层的快照。

    替换它不会替换被投屏的视频。rect 缺席表示覆盖整份文档。'''
    键:str
    帧率:float
    数据:dict
    矩形:dict|None=None

    def 转字典(自身)->dict:
        '写成线协议字典'
        结果={'key':自身.键,'frameRate':自身.帧率,'data':dict(自身.数据)}
        if 自身.矩形 is not None:
            结果['rect']=dict(自身.矩形)
        return 结果


@数据类(frozen=True)
class 投屏失败:
    '一次投屏为什么停下'
    码:str
    细节:str|None=None

    def 转字典(自身)->dict:
        '写成线协议字典'
        结果={'code':自身.码}
        if 自身.细节 is not None:
            结果['detail']=自身.细节
        return 结果


@数据类(frozen=True)
class 投屏状态:
    '活投屏状态；每条事件替换这次投屏此前的状态'
    标识:str
    活动:bool
    状态名:str#starting / streaming / failed
    窗口:投屏窗口|None=None
    媒体:投屏媒体|None=None
    覆盖层:tuple=()
    失败:投屏失败|None=None

    def 转字典(自身)->dict:
        '写成线协议字典。缺席字段不写键'
        结果={'id':自身.标识,'active':自身.活动,'status':自身.状态名}
        if 自身.窗口 is not None:
            结果['window']=自身.窗口.转字典()
        if 自身.媒体 is not None:
            结果['media']=自身.媒体.转字典()
        if len(自身.覆盖层)>0:
            结果['overlays']=[项.转字典() for 项 in 自身.覆盖层]
        if 自身.失败 is not None:
            结果['failure']=自身.失败.转字典()
        return 结果
