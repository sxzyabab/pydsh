'沙箱的 harness.defineTool 与 harness.handle：规范化输入，克隆输出'
from __future__ import annotations
from collections.abc import Callable as 可调用
from dataclasses import dataclass as 数据类
from ...基础设施.通用工具 import 获取内部数据,设置内部数据
from ...内核.工具 import 工具定义工具,模式校验工具
from .异常 import 宿主运行器错误
from .门面_json import 是否普通记录,克隆json,描述返回
from .门面_模式 import 规范化参数模式规格

__all__=[
    '处理登记','是否内容块形态','断言已渲染内容',
    '沙箱定义工具','规范化处理函数','沙箱登记工具',
]

_动态工具键='门面规则.动态工具'#defineTool 造出的定义上的布尔标记，不指回定义

def 标记动态工具(工具:object)->object:
    '钉上动态工具标记。标记落在定义自己的内部数据上'
    设置内部数据(工具,_动态工具键,True)
    return 工具

def 断言动态工具(工具:object):
    '必须是 harness.defineTool 的返回'
    if 获取内部数据(工具,_动态工具键,False) is not True:
        raise 宿主运行器错误('动态工具登记必须使用 harness.defineTool(...) 返回的工具')

def 是否内容块形态(记录:object)->bool:
    '带字符串 type 的普通对象'
    return 是否普通记录(记录) and isinstance(记录.get('type'),str)

def 断言已渲染内容(内容列表:object)->list:
    '校验并交出内容块列表'
    if isinstance(内容列表,list) and all(是否内容块形态(内容项) for 内容项 in 内容列表):
        return 内容列表
    raise 宿主运行器错误(
        f'output.render 返回了 {描述返回(内容列表)} —— 必须返回内容块数组：\n'
        "  ✓ return [{ type: 'text', text: String(value) }]"
    )

def 沙箱定义工具(选项:object)->object:
    '交给沙箱的 harness.defineTool：规范化 parameters 与 execute 返回'
    #options、output 与 execute 先过形状
    if not 是否普通记录(选项):
        raise 宿主运行器错误('harness.defineTool options 必须是对象')
    规范化=规范化参数模式规格(选项.get('parameters'))
    if not 是否普通记录(选项.get('output')):
        raise 宿主运行器错误('harness.defineTool output 必须声明 { schema, render, presentationMeta? }')
    输出=选项['output']
    if not callable(输出.get('render')):
        raise 宿主运行器错误('harness.defineTool output.render 必须是函数')
    if 输出.get('presentationMeta') is not None and not callable(输出.get('presentationMeta')):
        raise 宿主运行器错误('harness.defineTool output.presentationMeta 若出现则必须是函数')
    if not callable(选项.get('execute')):
        raise 宿主运行器错误('harness.defineTool execute 必须是函数')
    模式=克隆json(输出['schema'],'harness.defineTool output.schema')
    原始执行=选项['execute']
    原始渲染=输出['render']
    原始呈现=输出.get('presentationMeta')
    输出体={'schema':模式}
    #render、呈现和 execute 的结果都先克隆
    def 渲染(参数:object,结果值:object)->list:
        '克隆并收窄内容块'
        return 断言已渲染内容(克隆json(原始渲染(参数,结果值),'harness.defineTool output.render result'))
    输出体['render']=渲染
    if 原始呈现 is not None:
        def 呈现元数据(参数:object,结果值:object)->object:
            '克隆呈现元数据'
            return 克隆json(原始呈现(参数,结果值),'harness.defineTool output.presentationMeta result')
        输出体['presentationMeta']=呈现元数据
    def 执行(参数:object,执行上下文:object)->object:
        '克隆 execute 返回'
        return 克隆json(原始执行(参数,执行上下文),'harness.defineTool execute result')
    #根注解并回参数后再标成动态工具
    工具=工具定义工具.定义工具({
        'name':选项['name'],
        'description':选项['description'],
        'parameters':规范化['spec'],
        'output':输出体,
        'execute':执行,
        'timeoutMs':选项.get('timeoutMs'),
        'deferLoading':选项.get('deferLoading'),
        'projectContent':选项.get('projectContent'),
        'finalizeContent':选项.get('finalizeContent'),
        'presentCall':选项.get('presentCall'),
        'presentResult':选项.get('presentResult'),
        'isConcurrencySafe':选项.get('isConcurrencySafe'),
    })
    参数={**工具.参数模式}
    if 'rootAnnotations' in 规范化:
        参数={**参数,**规范化['rootAnnotations']}
    模式校验工具.断言受支持(参数)
    return 标记动态工具(工具.换参数模式(参数))

@数据类(frozen=True)
class 处理登记:
    'harness.handle 收下一对方法名和处理函数'
    方法:str
    处理:object

def 规范化处理函数(方法:object,函数:object)->处理登记:
    '规范化 harness.handle 登记'
    if not isinstance(方法,str) or 方法=='':
        raise 宿主运行器错误('harness.handle(method, fn) 需要非空的方法名字符串')
    if not callable(函数):
        raise 宿主运行器错误(f'harness.handle("{方法}") 的第二个参数必须是处理函数')
    def 处理(参数:object)->object:
        '克隆处理结果'
        return 克隆json(函数(参数),f'harness.handle("{方法}") result')
    return 处理登记(方法,处理)

def 沙箱登记工具(上下文:object,工具:object)->object:
    '在真实 tools 服务上登记已标记的动态工具'
    断言动态工具(工具)
    return 上下文.tools.登记(工具)
