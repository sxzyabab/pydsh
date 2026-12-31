'沙箱的 harness.defineTool 与 harness.handle：规范化输入，克隆输出'
from __future__ import annotations
lazy from collections.abc import Callable as 可调用
lazy from dataclasses import dataclass as 数据类
lazy from ...基础设施.通用工具 import 获取内部数据,设置内部数据
lazy from ...基础设施.通用工具 import 紧凑json编码,截断utf8字节,utf8字节数
lazy from ...内核.工具 import 外部声明,工具定义工具
lazy from ...类型化远程调用.协议 import 线模式校验
lazy from .异常 import 宿主运行器错误
lazy from .门面_json import json门面工具,返回预览上限
lazy from .门面_模式 import 模式规范化工具

__all__=[
    '处理登记','沙箱定义工具','动态工具门面工具',
]

_动态工具键='门面规则.动态工具'#defineTool 造出的定义上的布尔标记，不指回定义

def 沙箱定义工具(选项:object)->object:
    '交给沙箱的 harness.defineTool：规范化 parameters 与 execute 返回'
    #options、output 与 execute 先过形状
    if not json门面工具.是否普通记录(选项):
        raise 宿主运行器错误('harness.defineTool options 必须是对象')
    规范化=模式规范化工具.规范化参数模式规格(选项.get('parameters'))
    if not json门面工具.是否普通记录(选项.get('output')):
        raise 宿主运行器错误('harness.defineTool output 必须声明 { schema, render, presentationMeta? }')
    输出=选项['output']
    if not callable(输出.get('render')):
        raise 宿主运行器错误('harness.defineTool output.render 必须是函数')
    if 输出.get('presentationMeta') is not None and not callable(输出.get('presentationMeta')):
        raise 宿主运行器错误('harness.defineTool output.presentationMeta 若出现则必须是函数')
    if not callable(选项.get('execute')):
        raise 宿主运行器错误('harness.defineTool execute 必须是函数')
    参数模式=json门面工具.克隆json(规范化['spec'],'harness.defineTool parameters')
    if 'rootAnnotations' in 规范化:
        参数模式={**参数模式,**json门面工具.克隆json(规范化['rootAnnotations'],'harness.defineTool parameters')}
    输出模式=json门面工具.克隆json(输出['schema'],'harness.defineTool output.schema')
    线模式校验.断言受支持(参数模式)
    线模式校验.断言受支持(输出模式)
    原始执行=选项['execute']
    原始渲染=输出['render']
    原始呈现=输出.get('presentationMeta')

    #render、呈现和 execute 的结果都先克隆
    def 渲染(参数:object,结果值:object)->list:
        '克隆并收窄内容块'
        内容列表=json门面工具.克隆json(原始渲染(参数,结果值),'harness.defineTool output.render result')
        if isinstance(内容列表,list) and all(json门面工具.是否普通记录(内容项) and isinstance(内容项.get('type'),str) for 内容项 in 内容列表):
            return 内容列表
        预览文本=紧凑json编码(内容列表)
        if utf8字节数(预览文本)<=返回预览上限:
            预览=预览文本
        else:
            预览=截断utf8字节(预览文本,返回预览上限)+'…'
        raise 宿主运行器错误(
            f'output.render 返回了 {预览} —— 必须返回内容块数组：\n'
            "  ✓ return [{ type: 'text', text: String(value) }]"
        )

    def 呈现元数据(参数:object,结果值:object)->object:
        '克隆呈现元数据'
        return json门面工具.克隆json(原始呈现(参数,结果值),'harness.defineTool output.presentationMeta result')

    def 执行(参数:object,执行上下文:object)->object:
        '克隆 execute 返回'
        return json门面工具.克隆json(原始执行(参数,执行上下文),'harness.defineTool execute result')

    #参数与输出由 JS 侧的线协议模式给出，工具自带投影与校验
    工具=工具定义工具.构造外部定义(
        选项['name'],
        选项['description'],
        执行,
        外部声明(
            参数模式=参数模式,
            校验参数=lambda 值: 线模式校验.校验值(参数模式,值,''),
            校验输出=lambda 值: 线模式校验.校验值(输出模式,值,'value'),
        ),
        渲染=渲染,
        呈现元数据=呈现元数据 if 原始呈现 is not None else None,
    )
    设置内部数据(工具,_动态工具键,True)
    return 工具

@数据类(frozen=True)
class 处理登记:
    'harness.handle 收下一对方法名和处理函数'
    方法:str
    处理:object

class 动态工具门面工具:
    '在真实 tools 服务上登记已标记的动态工具'

    @staticmethod
    def 沙箱登记工具(上下文:object,工具:object)->object:
        '必须是 harness.defineTool 的返回，再交给真实 tools 服务'
        if 获取内部数据(工具,_动态工具键,False) is not True:
            raise 宿主运行器错误('动态工具登记必须使用 harness.defineTool(...) 返回的工具')
        return 上下文.tools.登记定义(工具)
