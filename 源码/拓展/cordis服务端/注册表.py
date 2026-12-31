'进程本地动态插件注册表及其不透明身份铸造'
from __future__ import annotations
lazy import threading
lazy from dataclasses import dataclass as 数据类,field as 字段

__all__=[
    '动态cordis注册表',
    '插件包元','活动运行','最近运行','插件清单行',
    '插件包定义','半边状态','失败诊断','尝试记录','活动运行记录',
    '插件记录','待审批请求','激活计划','启动槽','渲染失败记录',
]


@数据类(frozen=True)
class 插件包元:
    '清单里一份不可变包'
    包标识:object
    名称:object
    用途:object
    有宿主半:bool
    有客户端半:bool


@数据类(frozen=True)
class 活动运行:
    '当前正在跑的激活'
    运行标识:object
    包标识:object


@数据类(frozen=True)
class 最近运行:
    '最近一次激活尝试'
    运行标识:object
    包标识:object
    状态:str
    审批请求标识:object=None
    错误消息:object=None
    错误阶段:object=None


@数据类(frozen=True)
class 插件清单行:
    '盘点交回的一行插件'
    插件标识:object
    会话标识:object
    包列表:tuple
    当前包标识:object=None
    下一包标识:object=None
    活动运行:活动运行|None=None
    最近运行:最近运行|None=None


@数据类(frozen=True)
class 插件包定义:
    '一份不可变包定义，含源码'
    包标识:object
    名称:object
    用途:object
    宿主码:object=None
    客户端码:object=None


@数据类
class 半边状态:
    '宿主半或客户端半的当前状态'
    状态:str
    等待:tuple=()
    错误:object=None

    def 转字典(自身)->dict:
        '写成线上半边状态'
        结果={'status':自身.状态,'waitingFor':list(自身.等待)}
        if 自身.错误 is not None:
            结果['error']=自身.错误
        return 结果


@数据类
class 失败诊断:
    '一次激活失败的结构化诊断'
    阶段:str
    消息:object
    插件标识:object
    包标识:object
    运行标识:object
    栈:object=None
    原文:object=None

    def 转字典(自身)->dict:
        '写成线上诊断'
        结果={
            'phase':自身.阶段,
            'message':自身.消息,
            'pluginId':自身.插件标识,
            'packageId':自身.包标识,
            'pluginRunId':自身.运行标识,
        }
        if 自身.栈 is not None:
            结果['stack']=自身.栈
        if type(自身.原文) is dict:
            for 键名,取值 in 自身.原文.items():
                if 键名 not in 结果:
                    结果[键名]=取值
        return 结果


@数据类
class 尝试记录:
    '一次激活尝试'
    运行标识:object
    包标识:object
    模式:str
    状态:str
    宿主:半边状态
    客户端:半边状态
    审批请求标识:object=None
    需要审批:object=None
    错误:失败诊断|None=None

    def 转字典(自身)->dict:
        '写成线上尝试'
        结果={
            'pluginRunId':自身.运行标识,
            'packageId':自身.包标识,
            'mode':自身.模式,
            'status':自身.状态,
            'host':自身.宿主.转字典(),
            'client':自身.客户端.转字典(),
        }
        if 自身.审批请求标识 is not None:
            结果['approvalRequestId']=自身.审批请求标识
        if 自身.需要审批 is not None:
            结果['requiresApproval']=自身.需要审批
        if 自身.错误 is not None:
            结果['error']=自身.错误.转字典()
        return 结果


@数据类
class 渲染失败记录:
    '活动运行上记下的客户端渲染失败'
    槽:object
    消息:object
    已恢复:bool
    原文:object=None

    def 转字典(自身)->dict:
        '写成线上渲染失败'
        if type(自身.原文) is dict:
            结果={}
            for 键名,取值 in 自身.原文.items():
                结果[键名]=取值
            return 结果
        return {'slot':自身.槽,'message':自身.消息,'abdicated':自身.已恢复}


@数据类
class 活动运行记录:
    '插件上正在跑的一次激活'
    运行标识:object
    包标识:object
    处理表:dict=字段(default_factory=dict)
    拆除表:list=字段(default_factory=list)
    已报失败:set=字段(default_factory=set)
    纤程:object=None
    为请求启动:object=None
    渲染失败:渲染失败记录|None=None


@数据类
class 插件记录:
    '注册表里的一个动态插件'
    插件标识:object
    会话标识:object
    包表:dict=字段(default_factory=dict)
    已批客户端包:set=字段(default_factory=set)
    已批后续版本:bool=False
    当前包标识:object=None
    下一包标识:object=None
    运行:活动运行记录|None=None
    最近运行:尝试记录|None=None


@数据类(frozen=True)
class 待审批请求:
    '一条待决运行请求'
    智能体标识:object
    插件标识:object
    包标识:object
    运行标识:object
    模式:str
    需要审批:bool


@数据类
class 激活计划:
    '一次激活解析结果。失败时只有回执'
    成功:bool
    回执:object=None
    插件:插件记录|None=None
    定义:插件包定义|None=None
    模式:object=None


class 启动槽:
    '同一插件一路启动的等待槽'
    def __init__(自身):
        '本线程占槽'
        自身.完成=threading.Event()
        自身.线程=threading.get_ident()
        自身.结果=None
        自身.错误=None
        自身.有错误=False


class 动态cordis注册表:
    """注册表、身份铸造与待审批索引。
    插件记录是插件记录对象
    """
    def __init__(自身):
        '空表，序号从 1 起'
        自身._插件表={}
        自身._待处理请求={}
        自身._下一插件=1
        自身._下一包=1
        自身._下一运行=1
        自身._下一审批=1

    def 铸造插件标识(自身,前缀:str)->str:
        '铸造语义插件标识，不复用先前后缀'
        while True:
            标识=f'{前缀}-{自身._下一插件}'
            自身._下一插件+=1
            if 标识 not in 自身._插件表:
                return 标识

    def 铸造包标识(自身)->str:
        '铸造不可变包标识'
        标识=f'pkg-{自身._下一包}'
        自身._下一包+=1
        return 标识

    def 铸造运行标识(自身)->str:
        '铸造激活标识'
        标识=f'run-{自身._下一运行}'
        自身._下一运行+=1
        return 标识

    def 铸造审批标识(自身)->str:
        '铸造审批请求标识'
        标识=f'approval-{自身._下一审批}'
        自身._下一审批+=1
        return 标识

    def __setitem__(自身,插件标识:object,插件:插件记录):
        '按稳定标识加入一个插件'
        自身._插件表[插件标识]=插件

    def __getitem__(自身,标识:object)->插件记录|None:
        '读一个插件；缺席则为 None'
        if 标识 not in 自身._插件表:
            return None
        return 自身._插件表[标识]

    def __delitem__(自身,标识:object):
        '删除一个插件及其全部包版本'
        if 标识 not in 自身._插件表:
            raise KeyError(标识)
        del 自身._插件表[标识]

    def __iter__(自身):
        '按创建顺序读全部插件'
        return iter(自身._插件表.values())

    def 会话下(自身,会话标识:object)->list:
        '按创建顺序读某会话的插件'
        return [插件 for 插件 in 自身 if 插件.会话标识==会话标识]

    def 武装请求(自身,标识:object,待处理:待审批请求):
        '发布一条待审批'
        自身._待处理请求[标识]=待处理

    def 窥视请求(自身,标识:object)->待审批请求|None:
        '读一条待审批但不认领；缺席则为 None'
        if 标识 not in 自身._待处理请求:
            return None
        return 自身._待处理请求[标识]

    def 认领请求(自身,标识:object)->待审批请求|None:
        """认领一条待审批；先到的回答获胜。
        已落定则 None
        """
        if 标识 not in 自身._待处理请求:
            return None
        待处理=自身._待处理请求[标识]
        del 自身._待处理请求[标识]
        return 待处理

    def 卸下请求(自身,标识:object):
        '取消一条待审批'
        if 标识 in 自身._待处理请求:
            del 自身._待处理请求[标识]

    def 待决请求(自身,插件标识:object)->object:
        '查找某插件的待审批标识；没有则为 None'
        for 请求标识,请求 in 自身._待处理请求.items():
            if 请求.插件标识==插件标识:
                return 请求标识
        return None
