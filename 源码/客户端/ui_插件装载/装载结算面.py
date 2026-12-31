'安装结算：交给 Host、核对丢失的应答、取消与结果收起'
from __future__ import annotations
lazy from typing import TYPE_CHECKING as 仅类型检查
lazy from uuid import uuid4
lazy from .异常 import 远程应答错误
lazy from .装载存储 import (
    安装状态,安装失败,注册表尝试,服务结果工具,变化事件,动作失败提示,取消提示,
    安装请求,取消请求,
)
if 仅类型检查:
    from .装载存储 import 安装主体

__all__=['装载结算面']


class 装载结算面:
    '把已检查的规格交给 Host，并收起结果'

    def 开始安装(自身,主体:安装主体,已允许:tuple|None=None):
        '把已检查的规格交给 Host'
        # 记下这次请求，对话框标成启动中
        请求标识=str(uuid4())
        请求=安装请求(请求标识=请求标识)
        自身.请求=请求
        安装=自身.状态.安装
        安装.清结果('starting',主体)
        安装.请求标识=请求标识
        自身.上下文.广播(变化事件)
        # 交给 Host；应答丢了就改成不确定再核对
        def 安装组合包()->object:
            '请 Host 安装这个规格'
            return 自身.上下文.pluginManager.安装组合包(主体.规格,主体.成选项(请求标识,已允许))
        结果=服务结果工具.收取(安装组合包)
        if 自身.已拆除 or 自身.请求 is not 请求:
            return
        if 结果.get('ok') is not True:
            请求.应答丢失=True
            自身.安装不确定('result',结果['error']['message'])
            自身.核对安装()
            return
        自身.结算安装(结果['value'])

    def 核对安装(自身):
        '丢失的应答向 Host 再要一次。没有活动任务就是未知'
        请求=自身.请求
        if 请求 is None or 请求.应答丢失 is not True or 请求.恢复中 is True:
            return
        请求.恢复中=True
        结果={'ok':False,'error':{'code':'missing','message':'本树没有 pluginManager.waitForInstall'}}
        if 自身.已拆除 or 自身.请求 is not 请求:
            return
        请求.恢复中=False
        if 结果.get('ok') is not True:
            自身.安装不确定('result',结果['error']['message'])
            return
        if 结果['value'] is not None:
            自身.结算安装(结果['value'])
            return
        自身.请求=None
        安装=自身.状态.安装
        安装.阶段='unknown'
        安装.失败=None
        安装.记退出码(None)
        自身.上下文.广播(变化事件)
        自身.通知隐藏安装('unknown')
        自身.加载()

    def 结算安装(自身,结果:dict):
        '按 Host 的应答收起对话框'
        安装=自身.状态.安装
        自身.请求=None
        # 记下这次实际问过的源
        问过=None
        if 结果.get('registries') is not None:
            总数=0 if 安装.尝试 is None else 安装.尝试.总数
            if len(结果['registries'])>总数:
                总数=len(结果['registries'])
            问过=注册表尝试(注册表列=tuple(结果['registries']),总数=总数)
        # 取消回到规格；失败留下原因；其余记成完成
        if 结果['application']=='cancelled':
            自身.再给规格(取消提示(序号=自身.下一提示()))
        elif 结果['application']=='failed':
            包结果=结果.get('packageResult')
            退出=None if 包结果 is None else 包结果.get('exitCode')
            安装.阶段='failed'
            安装.记退出码(退出)
            安装.失败=安装失败.从变更结果(结果)
            if 问过 is not None:
                安装.尝试=问过
            自身.上下文.广播(变化事件)
        else:
            安装.阶段='done'
            安装.记退出码(0)
            安装.失败=None
            安装.已安装=结果.get('bundle')
            安装.已安装版本=结果.get('version')
            安装.需重启=结果['application']=='restart-required'
            安装.已允许构建=() if 结果.get('approvedBuilds') is None else tuple(结果['approvedBuilds'])
            if 问过 is not None:
                安装.尝试=问过
            安装.重启原因=结果.get('restartReason')
            自身.上下文.广播(变化事件)
        # 带选择的完成去应用并高亮，然后重读列表
        完成=自身.状态.安装
        if 完成.阶段=='done' and 完成.主体 is not None and 完成.主体.带选择() and 结果.get('bundle') is not None:
            自身.已应用({'ok':True,'value':结果},结果['bundle'])
            自身.状态.高亮=结果['bundle']
            自身.上下文.广播(变化事件)
        阶段=自身.状态.安装.阶段
        if 阶段 in ('done','failed'):
            自身.通知隐藏安装(阶段)
        自身.加载()

    def 安装不确定(自身,不确定:str,原因:str):
        '丢失应答、取消未确认，或还在等 Host 接受'
        安装=自身.状态.安装
        安装.阶段='applying' if 安装.阶段=='applying' else 'unconfirmed'
        安装.失败=安装失败(原因=原因,不确定=不确定)
        自身.上下文.广播(变化事件)
        自身.通知隐藏安装('unconfirmed')

    def 允许构建并重试(自身):
        '允许失败运行留下的脚本，并再跑同一规格'
        安装=自身.状态.安装
        待允许=() if 安装.失败 is None else 安装.失败.待允许构建
        if 安装.阶段!='failed' or 安装.主体 is None or len(待允许)==0:
            return
        自身.开始安装(安装.主体,待允许)

    def 取消安装(自身):
        '检查或失败立刻回到规格。Host 拥有的运行要等它自己停'
        安装=自身.状态.安装
        if 安装.阶段 in ('checking','failed','unknown'):
            自身.再给规格()
            return
        请求=自身.请求
        if 安装.阶段 not in ('starting','running','unconfirmed') or 请求 is None:
            return
        if 请求.取消 is not None and 请求.取消.等待开始 is not True:
            return
        取消=取消请求()
        请求.取消=取消
        自身.发送取消(请求,取消)

    def 发送取消(自身,请求:安装请求,取消:取消请求):
        '抢在安装开始前的取消，等 Host 确认这次请求后再试'
        # 先标成取消中，再请 Host 取消这次请求
        已确认=请求.已确认
        取消.等待开始=False
        安装=自身.状态.安装
        安装.阶段='cancelling'
        安装.失败=None
        自身.上下文.广播(变化事件)
        def 取消安装()->object:
            '请 Host 取消这次安装'
            return 自身.上下文.pluginManager.取消安装(请求.请求标识)
        结果=服务结果工具.收取(取消安装)
        # 按应答回到规格、改成收尾，或等请求被确认后再试
        if 自身.已拆除 or 自身.请求 is not 请求 or 请求.取消 is not 取消:
            return
        if 结果.get('ok') is not True:
            取消.等待开始=请求.已确认 is not True
            if 请求.已确认 is True:
                请求.取消=None
            自身.安装不确定('result' if 请求.应答丢失 else 'cancellation',结果['error']['message'])
            return
        if 结果['value']['status']=='cancelled':
            自身.再给规格(取消提示(序号=自身.下一提示()))
            自身.加载()
            return
        if 结果['value']['status']=='too-late':
            请求.已确认=True
            请求.取消=None
            自身.状态.安装.阶段='applying'
            自身.上下文.广播(变化事件)
            自身.通知隐藏安装('applying')
            自身.核对安装()
            return
        if 请求.应答丢失 is True:
            请求.取消=None
            自身.安装不确定('result','')
            自身.核对安装()
            return
        if not 已确认 and 自身.状态.安装.阶段!='applying':
            if 请求.已确认 is True:
                自身.发送取消(请求,取消)
            else:
                取消.等待开始=True
                自身.安装不确定('acceptance','')
            return
        请求.取消=None
        自身.安装不确定('cancellation','')

    def 启用已安装(自身):
        '启用刚装上的组合包，然后关掉对话框并在列表里标出'
        安装=自身.状态.安装
        if 安装.阶段!='done' or 安装.启用中 is True:
            return
        名=安装.已安装
        安装.启用中=True
        自身.上下文.广播(变化事件)
        if 名 is not None:
            def 启用组合包()->object:
                '请 Host 启用刚装上的组合包'
                return 自身.上下文.pluginManager.设置组合包启用(名,True)
            结果=服务结果工具.收取(启用组合包)
            if 自身.已拆除:
                return
            try:
                自身.已应用(结果,名)
            except 远程应答错误 as 错误:
                自身.状态.提示=动作失败提示.从错误(错误,名,'enable',自身.下一提示())
                自身.上下文.广播(变化事件)
        自身.状态.安装=安装状态.新空闲()
        自身.状态.高亮=名
        自身.上下文.广播(变化事件)
        自身.加载()
