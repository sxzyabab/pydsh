'名册的远端读写与展示折叠。名册里的每个条目保持远端原样，键名随线协议'
from __future__ import annotations
from dataclasses import dataclass as 数据类
from typing import TYPE_CHECKING as 仅类型检查
from ...预设.智能体预设注册表 import 是否内置预设,预设名册 as 宿主预设名册#出厂判定与名册形状
from .异常 import 预设错误
if 仅类型检查:
    from ...依赖.cordis import 上下文

__all__=[
    '设置命名空间','预设服务缺席代码','编码工具预设','组装记录',
    '设置状态','预设展示',
    '读名册','读组装','选择预设','写默认预设','设置快照','取失败说明',
    '是健康预设','是创造入口可用','是编码工具预设','取预设展示',
    '取默认条目','取预设条目',
]

设置命名空间='agent-preset-registry'#宿主设置命名空间
预设服务缺席代码='gateway/invocation-unavailable'#部署没挂预设服务
编码工具预设=('ptc','minimal')#受编码工具偏好控制的两份内置预设


@数据类(frozen=True)
class 组装记录:
    '一份预设读回来的标题与正文'
    标题:str
    正文:str


@数据类(frozen=True)
class 设置状态:
    '预设设置这一份表单能否写、当前修订'
    可写:bool
    修订:int|None


@数据类(frozen=True)
class 预设展示:
    '名册条目折成界面要的两句说明。说明缺席时是 None'
    名称:str
    说明:str|None


def 读名册(上下文:上下文)->tuple:
    '读远端名册。预设服务缺席按空名册处理，其它拒绝折成失败说明'
    try:
        名册=上下文.agentPresets.远程列出()
    except Exception as 错误:
        if getattr(错误,'code',None)==预设服务缺席代码:
            return True,宿主预设名册(())
        return False,取失败说明(错误)
    return True,名册


def 读组装(上下文:上下文,标识:str)->tuple:
    '读一份预设的组装。成功给 组装记录，失败给说明字符串'
    try:
        文档=上下文.agentPresets.读取文档(标识)
    except Exception as 错误:
        return False,取失败说明(错误)
    标题=文档.名称
    if not isinstance(标题,str) or 标题=='':
        标题=标识
    return True,组装记录(标题=标题,正文=文档.内容)


def 选择预设(上下文:上下文,会话标识:str,预设标识:str)->tuple:
    '用上下文.agents 取会话的智能体，再交给预设服务写进会话。成功返回新预设标识，失败返回说明；agents 与 agentPresets 都由依赖保证，缺了启动期就等'
    try:
        智能体=上下文.agents.获取(会话标识)
        标识=上下文.agentPresets.选择(智能体,预设标识)
    except Exception as 错误:
        return False,取失败说明(错误)
    return True,标识


def 写默认预设(上下文:上下文,标识:str,期望修订:int|None=None)->str|None:
    '把一份预设写成新建会话的默认。失败返回说明，成功返回 None'
    补丁={'selectedDefault':标识}
    设置=上下文.获取服务('settings',False)
    if 设置 is None:
        return '设置还没上线：持久化写回未实现，暂时不能保存默认预设'
    try:
        if 期望修订 is None:
            设置.合并用户节(设置命名空间,补丁)
        else:
            设置.合并用户节(设置命名空间,补丁,期望修订)
    except Exception as 错误:
        return 取失败说明(错误)
    return None


def 设置快照(上下文:上下文)->设置状态|None:
    '预设设置的可写状态与修订，折成 设置状态；服务缺席返回 None'
    表单=上下文.configForms.get(设置命名空间)
    快照=表单.读描述()
    if not isinstance(快照,dict):
        return None
    return 设置状态(可写=快照.get('writable') is True,修订=快照.get('revision'))


def 取失败说明(错误:object)->str:
    '远端错误取 message，异常取消息，其余转成字符串'
    if isinstance(错误,dict):
        消息=错误.get('message')
        if isinstance(消息,str):
            return 消息
    消息=getattr(错误,'message',None)
    if isinstance(消息,str):
        return 消息
    return str(错误)


def 是健康预设(预设条目:object)->bool:
    '没有 broken 的条目才能被选中'
    return 预设条目.损坏说明 is None


def 是创造入口可用(名册快照:object)->bool:
    '名册就绪且有一份健康的 cordis 预设。设置分区的创造入口与添加插件菜单的那一行共用这一处判定'
    if 名册快照.状态!='就绪':
        return False
    for 预设条目 in 名册快照.预设条目:
        if 预设条目.标识=='cordis' and 是健康预设(预设条目):
            return True
    return False


def 是编码工具预设(预设条目:object)->bool:
    '内置的 PTC 与极简预设受编码工具偏好控制'
    return 是否内置预设(预设条目) and 预设条目.标识 in 编码工具预设


def 取预设展示(预设条目:object)->预设展示:
    '内置预选用出厂说明，自定义预选用它自己的名称与说明'
    if 是否内置预设(预设条目):
        标识=预设条目.标识
        if 标识=='standard':
            return 预设展示(名称='标准模式',
                说明='处理代码、文件和资料，适合大多数任务。Agent 会按需使用检索、编辑和终端等工具。')
        if 标识=='ptc':
            return 预设展示(名称='PTC 模式',
                说明='包含标准模式的所有能力，更适合批量调用工具，并对结果进行筛选、整理、去重、统计或汇总的任务。')
        if 标识=='minimal':
            return 预设展示(名称='极简模式',
                说明='Agent 使用终端和图片读取工具，并支持上下文压缩，适合测试和对比其基础表现。')
        if 标识=='cordis':
            return 预设展示(名称='创造模式',
                说明='用对话定制 DSH：让 Agent 编写插件，添加新功能或界面；也能组合工具和提示词，创建自己的模式。')
        raise 预设错误('内置预设没有中文说明：'+标识)
    名称=预设条目.名称
    if not isinstance(名称,str) or 名称=='':
        名称=预设条目.标识
    return 预设展示(名称=名称,说明=预设条目.说明)


def 取默认条目(条目列:tuple)->object|None:
    '名册里标着默认的那一条，没有就用第一条，名册空时返回 None'
    for 预设条目 in 条目列:
        if 预设条目.是默认 is True:
            return 预设条目
    if len(条目列)>0:
        return 条目列[0]
    return None


def 取预设条目(名册快照:object,标识:str)->object|None:
    '名册里这一份条目，没有返回 None'
    for 预设条目 in 名册快照.预设条目:
        if 预设条目.标识==标识:
            return 预设条目
    return None
