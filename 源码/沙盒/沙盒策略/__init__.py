'沙箱政策服务：部署回落、显式附加目录，以及按会话解析的唯一所有者'
from __future__ import annotations
from typing import TYPE_CHECKING as 仅类型检查
from dataclasses import dataclass as 数据类
import os
from ...基础设施.通用工具 import 紧凑json编码
from ...依赖.cordis import 服务
from ...依赖.schemastery import 字符串字段,枚举字段,列表字段
from ...会话.会话投影 import 投影定义
from .会话模式 import (
    沙盒模式表,
    生效沙盒模式,
    设沙盒模式,
    折叠沙盒模式,
)
from .异常 import 沙箱政策错误
from . import 异常
from . import 会话模式
if 仅类型检查:
    from ...依赖.cordis import 上下文
    from ...内核.会话 import 会话

@数据类(frozen=True)
class 沙箱政策:
    '一次解析出的文件政策'
    模式:str
    工作区根:str
    附加可写根:tuple|None=None
    会话号:object=None

@数据类(frozen=True)
class 政策解析请求:
    '一次能力调用交给政策服务的会话与可选模式'
    会话:object=None
    模式:str|None=None

@数据类(frozen=True)
class 沙盒策略配置:
    '部署默认模式、回落工作区根与显式附加目录'
    模式:str
    工作区根:str|None
    附加可写根:tuple

    @classmethod
    def 从原始(类,原始:dict|None=None)->沙盒策略配置:
        '外部配置字典在这里收成对象'
        if 原始 is None:
            原始={}
        if type(原始) is not dict:
            raise 沙箱政策错误('sandbox-policy: 配置必须是对象')
        模式='read-only'
        if 'mode' in 原始 and 原始['mode'] is not None and 原始['mode']!='':
            模式=原始['mode']
        工作区根=None
        if 'workspaceRoot' in 原始 and 原始['workspaceRoot'] is not None:
            工作区根=原始['workspaceRoot']
        附加=()
        if 'additionalWritableRoots' in 原始 and 原始['additionalWritableRoots'] is not None:
            附加=tuple(原始['additionalWritableRoots'])
        return 类(模式,工作区根,附加)

def 解析工作区根(路径:object)->str:
    '保留执行世界的拼写。强制提供方再在自己的宿主上解析文件系统身份'
    if not isinstance(路径,str) or (not os.path.isabs(路径)) or '\0' in 路径:
        raise 沙箱政策错误('sandbox-policy: 工作区根必须是执行世界的绝对路径，且不含 NUL 字节')
    return 路径

def 解析附加可写根(根列表:object)->tuple|None:
    '空则没有附加授权。符号链接留给执行宿主解析'
    if 根列表 is None or len(根列表)==0:
        return None
    for 根 in 根列表:
        if not isinstance(根,str) or (not os.path.isabs(根)) or '\0' in 根:
            raise 沙箱政策错误('sandbox-policy: additionalWritableRoots 的每一项都必须是执行世界的绝对路径')
    return tuple(dict.fromkeys(根列表))

def 渲染政策上下文(政策:沙箱政策)->str:
    '渲染政策，不声称挂载了哪些能力。模式名和英文说明是模型看到的原文'
    模式值=政策.模式
    if 模式值=='read-only':
        return ('当前 DSH 文件政策：read-only。凡由 DSH 文件沙箱强制的可用操作，'
            '在常驻模式下都不能修改文件。不要仅凭这条政策拒绝必要的修改：'
            '正常尝试可用工具，并遵循它返回的拒绝与升级指引。')
    if 模式值=='workspace-write':
        附加句='' if 政策.附加可写根 is None else f' 额外可写目录：{紧凑json编码(政策.附加可写根)}。'
        return ('当前 DSH 文件政策：workspace-write。凡由 DSH 文件沙箱强制的可用操作，'
            '可以修改会话工作区下的文件：'
            f'{紧凑json编码(政策.工作区根)}。{附加句}某些平台临时区可能也可写。')
    if 模式值=='danger-full-access':
        return ('当前 DSH 文件政策：danger-full-access。DSH 文件沙箱不限制'
            '可用操作对文件的修改。')
    raise 沙箱政策错误(f'不可达的沙箱模式：{模式值}')

def 初始沙盒模式(会话头:object):
    '投影的初始槽。会话还没切换过模式'
    return None

def 校验沙盒模式(状态:object)->str|None:
    '投影状态只允许三档或尚未切换'
    if 状态 is None:
        return None
    if 状态 not in 沙盒模式表:
        raise 沙箱政策错误('沙箱模式投影状态不是已知模式')
    return 状态

配置模式={
    'mode':枚举字段('read-only','workspace-write','danger-full-access',默认值='read-only'),
    'workspaceRoot':字符串字段(),
    'additionalWritableRoots':列表字段(字符串字段(),默认值=[]),
}

class 沙箱政策插件(服务):
    '拥有部署默认模式、回落工作区根、显式附加目录，以及当前请求的政策段'
    依赖=['sessionProjections']
    Config=配置模式
    def __init__(自身,上下文:上下文,配置:dict):
        '记下部署默认，登记 sandboxMode 投影，并在系统提示词上贡献政策段'
        super().__init__(上下文,'sandboxPolicy')
        自身.配置=沙盒策略配置.从原始(配置)
        自身.默认模式=自身.配置.模式
        if 自身.配置.工作区根 is not None:
            自身.工作区根=解析工作区根(自身.配置.工作区根)
        else:
            自身.工作区根=解析工作区根(os.getcwd())
        自身.附加可写根=解析附加可写根(自身.配置.附加可写根)
        上下文.sessionProjections.登记(投影定义(
            'sandboxMode',1,校验沙盒模式,初始沙盒模式,折叠沙盒模式,
        ))
        def 挂提示(提示上下文:上下文,*位置参数:object):
            def 文本(组装上下文:dict)->str:
                '组装系统提示时写出政策段。没有智能体或会话则空'
                if 'agent' not in 组装上下文 or 组装上下文['agent'] is None:
                    return ''
                会话=组装上下文['agent'].session
                if 会话 is None:
                    return ''
                return 渲染政策上下文(自身.解析(政策解析请求(会话)))
            提示上下文.systemPrompt.上下文({
                'name':'sandbox:policy',
                'order':提示上下文.systemPrompt.获取上下文顺序('SANDBOX_POLICY'),
                'text':文本,
            })
        自身.ctx.依赖启动(['systemPrompt'],挂提示)

    def 解析(自身,请求:政策解析请求|None=None)->沙箱政策:
        '为一次能力调用解析完整政策。显式模式优先于会话覆盖，会话覆盖优先于部署默认'
        if 请求 is None:
            请求=政策解析请求()
        会话=请求.会话
        批准模式=请求.模式
        if 批准模式 is not None:
            模式值=批准模式
        elif 会话 is None:
            模式值=自身.默认模式
        else:
            覆盖=自身.覆盖于(会话)
            模式值=覆盖 if 覆盖 is not None else 自身.默认模式
        if 会话 is not None:
            会话头=会话.header
            工作目录=会话头['cwd'] if 'cwd' in 会话头 else None
            会话号=会话.id
        else:
            工作目录=None
            会话号=None
        根=解析工作区根(工作目录 if 工作目录 is not None else 自身.工作区根)
        return 沙箱政策(模式值,根,自身.附加可写根,会话号)

    def 覆盖于(自身,会话:会话)->str|None:
        '读会话覆盖，不应用部署默认。没有切换过则为 None'
        return 自身.ctx.sessionProjections.状态(会话,'sandboxMode')

__all__=[
    '配置模式','沙箱政策','政策解析请求','沙盒策略配置','沙箱政策插件','沙箱政策错误',
    '生效沙盒模式','设沙盒模式','沙盒模式表','解析工作区根','解析附加可写根','渲染政策上下文',
]
default=沙箱政策插件
