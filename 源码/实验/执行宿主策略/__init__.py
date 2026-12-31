'''按会话允许的执行宿主路由工具调用。

默认 switch 风格：模型用 change_host 切换。parameter 风格给工具加可选主机参数，
prefix 风格给每台执行宿主生成带前缀的副本。'''
from __future__ import annotations
lazy from collections.abc import Callable as 可调用
lazy from typing import TYPE_CHECKING as 仅类型检查,Literal
lazy from dataclasses import dataclass as 数据类
lazy from pydantic import BaseModel,ConfigDict,Field
lazy from ...依赖.cordis import 服务
lazy from .选择 import (
    主机不允许错误, 本机, 允许主机, 允许主机工具,
    允许主机记录类型, 选择投影,
)
lazy from .别名 import 执行宿主别名
if 仅类型检查:
    from ...依赖.cordis import 上下文

__all__=[
    '执行宿主策略插件','执行宿主策略配置','主机不允许错误',
    '允许主机','本机','执行宿主别名',
]


class 执行宿主策略配置(BaseModel):
    '风格与主机名。缺席的键取默认值，未知键拒绝'
    model_config=ConfigDict(extra='forbid',populate_by_name=True,frozen=True)
    风格:Literal['switch','parameter','prefix']=Field('switch',alias='style',description='主机选择的方式')
    参数名:str=Field('host',alias='parameter',min_length=1,description='parameter 风格下的参数名')
    分隔符:str=Field('_',alias='separator',min_length=1,description='prefix 风格下的分隔符')
    本机别名:str=Field('local',alias='localAlias',min_length=1,description='本机的展示别名')


class 执行宿主策略服务(服务):
    '''会话允许的主机与当前主机。

    操作都不联系任何主机。'''
    依赖=['execHosts','sessionProjections']

    def __init__(自身,上下文:上下文,别名:执行宿主别名,选择:选择投影):
        '登记服务'
        super().__init__(上下文,'execHostPolicy')
        自身.别名=别名
        自身.选择=选择

    def 设允许主机(自身,会话:object,主机列表:tuple):
        '替换该会话的工具调用可以在其上运行的机器'
        if len(主机列表)==0:
            raise 主机不允许错误('允许主机列表不能为空')
        见过=[]
        for 项 in 主机列表:
            for 已有 in 见过:
                if 允许主机工具.同机(已有,项):
                    raise 主机不允许错误('允许主机列表里同一台机器出现了两次')
            见过.append(项)
        自身.选择.记录允许(会话,tuple(主机列表))

    def 允许主机(自身,会话:object)->tuple:
        '读该会话允许的主机。记录之前只有本机'
        return 自身.选择.允许(会话)

    def 当前主机(自身,会话:object)->dict:
        '读该会话的工具调用所在的机器'
        return 自身.选择.当前(会话)

    def 设当前主机(自身,智能体:object,主机:dict):
        '让后续调用在列表包含的一台机器上运行'
        会话=智能体.session
        if not any(允许主机工具.同机(项,主机) for 项 in 自身.允许主机(会话)):
            raise 主机不允许错误(
                '会话不得使用该机器：'+自身.别名.展示(主机),
            )
        自身.选择.设当前(会话,主机)

    def 可切换主机(自身,会话:object)->bool:
        '列表是否包含多于一台机器'
        return len(自身.允许主机(会话))>1


class 执行宿主策略插件:
    '登记执行宿主策略服务与主机工具'
    依赖=['tools','execHosts','sessionProjections']
    可选依赖=['systemPrompt','workingDirectory']#缺了只影响上下文与目录记录
    Config=执行宿主策略配置

    def __init__(自身,上下文:上下文,配置值:执行宿主策略配置):
        '记下上下文与已校验配置'
        自身.上下文=上下文
        自身.配置=配置值

    def 初始化(自身):
        '登记服务与两个主机工具'
        上下文=自身.上下文
        别名=执行宿主别名(上下文.execHosts,自身.配置.本机别名)
        选择=选择投影(上下文)
        服务实例=执行宿主策略服务(上下文,别名,选择)
        上下文.execHostPolicy=服务实例
        自身._登记主机工具(上下文,别名,选择,服务实例)

    def _登记主机工具(自身,上下文:上下文,别名:执行宿主别名,选择:选择投影,服务实例:执行宿主策略服务):
        'switch 风格下登记 list_host 与 change_host'
        if 自身.配置.风格!='switch':
            return
        def 列出主机(参数:object,执行:object)->dict:
            '列出调用方会话可以使用的已注册机器'
            会话=执行.智能体.session if 执行.智能体 is not None else None
            允许=(本机,) if 会话 is None else 服务实例.允许主机(会话)
            return {'hosts':[别名.展示(项) for 项 in 允许]}
        def 切换主机(参数:object,执行:object)->dict:
            '选择后续调用所在的机器'
            if 执行.智能体 is None:
                raise 主机不允许错误('change_host 需要智能体')
            目标=参数['host']
            主机=别名.解析(目标,执行.智能体.session,选择)
            服务实例.设当前主机(执行.智能体,主机)
            return {'host':别名.展示(主机)}
        上下文.tools.登记({
            'name':'list_host',
            'description':'列出本会话可以使用的执行宿主名称。不连接这些机器，也不切换主机。',
            'parameters':{'type':'object','properties':{},'additionalProperties':False},
            'execute':列出主机,
        })
        上下文.tools.登记({
            'name':'change_host',
            'description':'选择后续工具调用所在的机器；工具名与参数不变。不支持所选主机的工具会失败。',
            'parameters':{
                'type':'object',
                'properties':{'host':{'type':'string','minLength':1}},
                'required':['host'],
                'additionalProperties':False,
            },
            'execute':切换主机,
        })


default=执行宿主策略插件
