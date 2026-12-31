'名册的远端读写与展示折叠。名册里的每个条目保持远端原样，键名随线协议'
from __future__ import annotations
lazy from dataclasses import dataclass as 数据类
lazy from typing import TYPE_CHECKING as 仅类型检查
lazy from ...预设.智能体预设注册表 import 内置预设判定工具#出厂判定
lazy from .异常 import 预设错误
if 仅类型检查:
    from ...依赖.cordis import 上下文

__all__=[
    '设置命名空间','预设服务缺席代码','编码工具预设','组装记录',
    '设置状态','预设展示','预设名册工具',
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


class 预设名册工具:
    '名册条目判定、展示折叠与远端选择'

    @staticmethod
    def 选择预设(上下文:上下文,会话标识:str,预设标识:str)->tuple:
        '用上下文.agents 取会话的智能体，再交给预设服务写进会话。成功返回新预设标识，失败返回说明；agents 与 agentPresets 都由依赖保证，缺了启动期就等'
        try:
            智能体=上下文.agents.获取(会话标识)
            标识=上下文.agentPresets.选择(智能体,预设标识)
        except Exception as 错误:
            return False,预设名册工具.取失败说明(错误)
        return True,标识

    @staticmethod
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

    @staticmethod
    def 是健康预设(预设条目:object)->bool:
        '没有 broken 的条目才能被选中'
        return 预设条目.损坏说明 is None

    @staticmethod
    def 是创造入口可用(名册快照:object)->bool:
        '名册就绪且有一份健康的 cordis 预设。设置分区的创造入口与添加插件菜单的那一行共用这一处判定'
        if 名册快照.状态!='就绪':
            return False
        for 预设条目 in 名册快照.预设条目:
            if 预设条目.标识=='cordis' and 预设名册工具.是健康预设(预设条目):
                return True
        return False

    @staticmethod
    def 是编码工具预设(预设条目:object)->bool:
        '内置的 PTC 与极简预设受编码工具偏好控制'
        return 内置预设判定工具.是否内置预设(预设条目) and 预设条目.标识 in 编码工具预设

    @staticmethod
    def 取预设展示(预设条目:object)->预设展示:
        '内置预选用出厂说明，自定义预选用它自己的名称与说明'
        if 内置预设判定工具.是否内置预设(预设条目):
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

    @staticmethod
    def 取默认条目(条目列:tuple)->object|None:
        '名册里标着默认的那一条，没有就用第一条，名册空时返回 None'
        for 预设条目 in 条目列:
            if 预设条目.是默认 is True:
                return 预设条目
        if len(条目列)>0:
            return 条目列[0]
        return None

    @staticmethod
    def 取预设条目(名册快照:object,标识:str)->object|None:
        '名册里这一份条目，没有返回 None'
        for 预设条目 in 名册快照.预设条目:
            if 预设条目.标识==标识:
                return 预设条目
        return None
