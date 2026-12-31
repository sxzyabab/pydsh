'侧栏终端就是终端注册表里的会话。本机控制器只交回元数据，屏幕读写仍走控制器'
from __future__ import annotations
lazy from typing import TYPE_CHECKING as 仅类型检查
lazy from ...终端.终端 import 终端错误,终端状态
if 仅类型检查:
    from ...依赖.cordis import 上下文
    from ...终端.终端 import 后端搭建规格,发送请求,读取请求
    from ...api.终端控制器 import 终端控制器插件
    from .配置 import 终端面板部署
__all__=['侧栏终端后端']

子智能体拒绝='子智能体不能打开终端，因为用户看不见它们；请改用 bash 执行 shell 命令。'

class 侧栏会话:
    '一次已经在侧栏里打开的终端'

    def __init__(自身,控制器:终端控制器插件,智能体:object,标识:str):
        '记下关闭时要用的身份'
        自身._控制器=控制器
        自身._智能体=智能体
        自身._标识=标识
        自身.motd=''
        自身.pid=None

    def 开始发送(自身,请求:发送请求):
        '输入由控制器的附着流拥有，注册表这条路写不进去'
        raise 终端错误('侧栏终端的输入由终端控制器的附着流拥有')

    def 读取回滚(自身,请求:读取请求):
        '屏幕不在元数据里'
        raise 终端错误('侧栏终端的屏幕不在控制器元数据上')

    def 状态(自身)->终端状态:
        '侧栏会话在注册表里只报仍在跑'
        return 终端状态('running')

    def 关闭(自身,原因:str):
        '关掉侧栏里的这一条'
        自身._控制器.close(自身._智能体,自身._标识)

class 侧栏终端后端:
    '注册表搭建时向终端控制器要一条侧栏终端'

    def __init__(自身,上下文:上下文,配置值:终端面板部署):
        '类型用配置里的后端类型'
        自身.type=配置值.后端类型
        自身._上下文=上下文
        自身._配置=配置值

    def 搭建(自身,规格:后端搭建规格)->侧栏会话:
        '子智能体的终端用户看不见，直接拒绝'
        智能体=规格.所有者
        头=智能体.session.请求头()
        来源=头['origin'] if type(头) is dict and 'origin' in 头 else None
        if 来源=='subagent':
            raise 终端错误(子智能体拒绝)
        自身._上下文.terminalController.create(智能体,{
            'id':规格.会话标识,
            'cols':自身._配置.列数,
            'rows':自身._配置.行数,
        },None)
        return 侧栏会话(自身._上下文.terminalController,智能体,规格.会话标识)
