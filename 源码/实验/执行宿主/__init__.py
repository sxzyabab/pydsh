'''执行宿主注册表：提供方贡献的执行宿主，注册表在它们上面运行已定义的函数。

本版把「执行宿主」收敛为进程内可运行的一层：提供方登记一个传输实现，
注册表负责函数定义、参数与结果的消息上限、取消与错误语义。'''
from __future__ import annotations
lazy from collections.abc import Callable as 可调用
lazy from typing import TYPE_CHECKING as 仅类型检查
lazy from dataclasses import dataclass as 数据类
lazy from ...依赖.cordis import 服务
if 仅类型检查:
    from ...依赖.cordis import 上下文

__all__=[
    '执行宿主错误','执行宿主未找到错误','执行宿主参数非法错误',
    '执行宿主信息','执行宿主能力','执行宿主注册表','执行宿主插件',
    '默认消息字节上限',
]

默认消息字节上限=8*1024*1024#一条消息的最大字节数


class 执行宿主错误(Exception):
    '执行宿主包的异常基类'


class 执行宿主未找到错误(执行宿主错误):
    '句柄不在注册表里'
    def __init__(自身,句柄:str):
        '记下缺失的句柄'
        自身.句柄=句柄
        super().__init__(f'执行宿主 {句柄!r} 未注册')
        自身.code='EXEC_HOST_UNKNOWN'


class 执行宿主参数非法错误(执行宿主错误):
    '参数或结果超出消息上限'
    def __init__(自身,消息:str):
        '记下原因'
        super().__init__(消息)
        自身.code='EXEC_HOST_INVALID_ARGUMENT'


@数据类(frozen=True)
class 执行宿主信息:
    '一条公开的执行宿主元数据。连接设置留在提供方内部'
    句柄:str
    显示名:str

    def 转字典(自身)->dict:
        '写成线协议字典'
        return {'handle':自身.句柄,'displayName':自身.显示名}


@数据类(frozen=True)
class 执行宿主能力:
    '守护进程报告的自身情况'
    平台:str
    工作目录:str
    家目录:str

    @classmethod
    def 从原始(类,原始:object)->执行宿主能力:
        '从传输交来的字典收成只读值'
        if not isinstance(原始,dict):
            raise 执行宿主参数非法错误('执行宿主能力必须是对象')
        return 类(原始['platform'],原始['cwd'],原始['home'])

    def 转字典(自身)->dict:
        '写成线协议字典'
        return {'platform':自身.平台,'cwd':自身.工作目录,'home':自身.家目录}


@数据类(frozen=True)
class 函数定义:
    '一份已绑定的自包含函数。定义时不联系任何执行宿主'
    名称:str
    函数:可调用
    参数校验:可调用=None
    结果校验:可调用=None


class 执行宿主注册表(服务):
    '提供方贡献的执行宿主注册表，它在这些执行宿主中运行已定义的函数'

    def __init__(自身,上下文:上下文,限制:int=默认消息字节上限):
        '登记服务。限制是每条消息的最大字节数'
        super().__init__(上下文,'execHosts')
        自身._提供方={}#句柄到传输实现
        自身._信息={}#句柄到元数据
        自身.限制=限制

    def 登记(自身,信息:执行宿主信息,传输:object)->可调用:
        '登记一个执行宿主及其传输，交回拆除器'
        句柄=信息.句柄
        if not isinstance(句柄,str) or 句柄=='':
            raise 执行宿主参数非法错误('执行宿主的句柄必须是非空字符串')
        if 句柄 in 自身._提供方:
            raise 执行宿主参数非法错误(f'执行宿主 {句柄!r} 已注册')
        自身._提供方[句柄]=传输
        自身._信息[句柄]=信息
        自身.ctx.广播('exec-hosts/change')
        def 拆除():
            if 自身._提供方.pop(句柄,None) is None:
                return
            自身._信息.pop(句柄,None)
            自身.ctx.广播('exec-hosts/change')
        return 拆除

    def 列出(自身)->list:
        '返回元数据快照，不含本机'
        return [自身._信息[句柄] for 句柄 in 自身._提供方]

    def 获取(自身,句柄:str)->执行宿主信息|None:
        '读当前注册项'
        return 自身._信息.get(句柄)

    def 能力(自身,句柄:str)->执行宿主能力:
        '询问该执行宿主报告的自身情况'
        传输=自身._取传输(句柄)
        return 执行宿主能力.从原始(传输.能力())

    def 定义(自身,名称:str,函数:可调用,参数校验:可调用=None,结果校验:可调用=None)->函数定义:
        '绑定一份自包含函数。定义时不与任何执行宿主通信'
        return 函数定义(名称,函数,参数校验,结果校验)

    def 运行(自身,定义:函数定义,句柄:str,参数:object=None)->object:
        '在该执行宿主上运行一次函数，交回其结果'
        传输=自身._取传输(句柄)
        自身._校验大小(定义.名称+' 的参数',参数)
        if 定义.参数校验 is not None:
            定义.参数校验(参数)
        结果=传输.运行(定义.名称,定义.函数,参数)
        自身._校验大小(定义.名称+' 的结果',结果)
        if 定义.结果校验 is not None:
            定义.结果校验(结果)
        return 结果

    def _取传输(自身,句柄:str)->object:
        '取传输实现，缺失就大声失败'
        传输=自身._提供方.get(句柄)
        if 传输 is None:
            raise 执行宿主未找到错误(句柄)
        return 传输

    def _校验大小(自身,标签:str,值:object):
        '按 UTF-8 字节数检查一条消息是否超过上限'
        from ...基础设施.通用工具 import 紧凑json编码,utf8字节数
        字节=utf8字节数(紧凑json编码(值))
        if 字节>自身.限制:
            raise 执行宿主参数非法错误(
                f'{标签} 为 {字节} 字节，超过 maxMessageBytes {自身.限制}',
            )


class 执行宿主插件:
    '在宿主组合上挂载执行宿主注册表'
    def __init__(自身,上下文:上下文):
        '记下上下文'
        自身.上下文=上下文

    def 初始化(自身):
        '登记服务'
        自身.上下文.execHosts=执行宿主注册表(自身.上下文)


default=执行宿主插件
