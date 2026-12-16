'侧栏终端就是终端注册表里的会话。本机控制器只交回元数据，屏幕读写仍走控制器'
from ...终端.终端 import 终端错误
__all__=['侧栏终端后端']

子智能体拒绝='子智能体不能打开终端，因为用户看不见它们；请改用 bash 执行 shell 命令。'

class 侧栏会话:
    '一次已经在侧栏里打开的终端'

    def __init__(自身,控制器,智能体,标识):
        '记下关闭时要用的身份'
        自身._控制器=控制器
        自身._智能体=智能体
        自身._标识=标识
        自身.motd=''

    def 开始发送(自身,请求):
        '输入由控制器的附着流拥有，注册表这条路写不进去'
        raise 终端错误('侧栏终端的输入由终端控制器的附着流拥有')

    def 读取回滚(自身,请求):
        '屏幕不在元数据里'
        raise 终端错误('侧栏终端的屏幕不在控制器元数据上')

    def 关闭(自身,原因):
        '关掉侧栏里的这一条'
        自身._控制器.close(自身._智能体,自身._标识)

class 侧栏终端后端:
    '注册表搭建时向终端控制器要一条侧栏终端'

    def __init__(自身,上下文,配置值):
        '类型用配置里的 backendType'
        自身.type=配置值['backendType']
        自身._上下文=上下文
        自身._配置=配置值

    def 搭建(自身,规格):
        '子智能体的终端用户看不见，直接拒绝'
        智能体=规格['owner']
        头=智能体.session.请求头() if hasattr(智能体.session,'请求头') else None
        来源=头.get('origin') if isinstance(头,dict) else None
        if 来源=='subagent':
            raise 终端错误(子智能体拒绝)
        自身._上下文.terminalController.create(智能体,{
            'id':规格['sessionId'],
            'cols':自身._配置['cols'],
            'rows':自身._配置['rows'],
        },None)
        return 侧栏会话(自身._上下文.terminalController,智能体,规格['sessionId'])
