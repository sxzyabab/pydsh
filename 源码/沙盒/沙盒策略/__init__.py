'沙箱政策服务：部署回落、显式附加目录，以及按会话解析的唯一所有者'
from dataclasses import dataclass
import os
from ...基础设施.通用工具 import 紧凑json编码
from ...依赖.cordis import 服务
from ...依赖.schemastery import 字符串字段,枚举字段,列表字段
from .会话模式 import (
    沙盒模式表,
    生效沙盒模式,
    设沙盒模式,
    折叠沙盒模式,
)
from .异常 import 沙箱政策错误

@dataclass
class 沙箱政策:
    '一次解析出的文件政策'
    模式:str
    工作区根:str
    附加可写根:list|None=None
    会话号:object=None

def 解析工作区根(路径):
    '保留执行世界的拼写。强制提供方再在自己的宿主上解析文件系统身份'
    if not isinstance(路径,str) or (not os.path.isabs(路径)) or '\0' in 路径:
        raise 沙箱政策错误('sandbox-policy: 工作区根必须是执行世界的绝对路径，且不含 NUL 字节')
    return 路径

def 解析附加可写根(根列表):
    '空则没有附加授权。符号链接留给执行宿主解析'
    if 根列表 is None or len(根列表)==0:
        return None
    for 根 in 根列表:
        if not isinstance(根,str) or (not os.path.isabs(根)) or '\0' in 根:
            raise 沙箱政策错误('sandbox-policy: additionalWritableRoots 的每一项都必须是执行世界的绝对路径')
    return tuple(dict.fromkeys(根列表))

def 渲染政策上下文(政策):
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

def 初始沙盒模式(会话头):
    '投影的初始槽。会话还没切换过模式'
    return None

def 校验沙盒模式(状态):
    '投影状态只允许三档或尚未切换'
    if 状态 is None:
        return None
    if 状态 not in 沙盒模式表:
        raise ValueError('沙箱模式投影状态不是已知模式')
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
    def __init__(自身,ctx,配置):
        '记下部署默认，登记 sandboxMode 投影，并在系统提示词上贡献政策段'
        super().__init__(ctx,'sandboxPolicy')
        自身.配置=配置
        if 'mode' in 配置 and 配置['mode'] is not None and 配置['mode']!='':
            自身.defaultMode=配置['mode']
        else:
            自身.defaultMode='read-only'
        if 'workspaceRoot' in 配置 and 配置['workspaceRoot'] is not None:
            自身.workspaceRoot=解析工作区根(配置['workspaceRoot'])
        else:
            自身.workspaceRoot=解析工作区根(os.getcwd())
        自身.additionalWritableRoots=解析附加可写根(配置['additionalWritableRoots'] if 'additionalWritableRoots' in 配置 else None)
        ctx.sessionProjections.登记({
            'key':'sandboxMode',
            'stateVersion':1,
            'stateSchema':校验沙盒模式,
            'init':初始沙盒模式,
            'apply':折叠沙盒模式,
        })
        def 挂提示(提示上下文,*位置参数):
            def 文本(组装上下文):
                '组装系统提示时写出政策段。没有智能体或会话则空'
                if 'agent' not in 组装上下文 or 组装上下文['agent'] is None:
                    return ''
                会话=组装上下文['agent'].session
                if 会话 is None:
                    return ''
                return 渲染政策上下文(自身.解析({'session':会话}))
            提示上下文.systemPrompt.上下文({
                'name':'sandbox:policy',
                'order':提示上下文.systemPrompt.获取上下文顺序('SANDBOX_POLICY'),
                'text':文本,
            })
        自身.ctx.依赖启动(['systemPrompt'],挂提示)

    def 解析(自身,请求=None):
        '为一次能力调用解析完整政策。显式模式优先于会话覆盖，会话覆盖优先于部署默认'
        if 请求 is None:
            请求={}
        会话=请求['session'] if 'session' in 请求 else None
        批准模式=请求['mode'] if 'mode' in 请求 else None
        if 批准模式 is not None:
            模式值=批准模式
        elif 会话 is None:
            模式值=自身.defaultMode
        else:
            覆盖=自身.覆盖于(会话)
            模式值=覆盖 if 覆盖 is not None else 自身.defaultMode
        if 会话 is not None:
            会话头=会话.header
            工作目录=会话头['cwd'] if 'cwd' in 会话头 else None
            会话号=会话.id
        else:
            工作目录=None
            会话号=None
        根=解析工作区根(工作目录 if 工作目录 is not None else 自身.workspaceRoot)
        附加=None if 自身.additionalWritableRoots is None else list(自身.additionalWritableRoots)
        return 沙箱政策(模式值,根,附加,会话号)

    def 覆盖于(自身,会话):
        '读会话覆盖，不应用部署默认。没有切换过则为 None'
        return 自身.ctx.sessionProjections.状态(会话,'sandboxMode')

__all__=[
    '配置模式','沙箱政策','沙箱政策插件','沙箱政策错误',
    '生效沙盒模式','设沙盒模式','沙盒模式表','解析工作区根','解析附加可写根','渲染政策上下文',
]
default=沙箱政策插件
