from ...依赖.schemastery import 字符串字段,列表字段,数字字段,布尔字段,整数字段,复合类型字段
from ...计算机操作.计算机操作 import 计算机操作提供方名
from ...mcp import mcp客户端

__all__=['计算机操作_cua驱动_mcp插件','配置']

配置=复合类型字段({
    'command':字符串字段(默认值='cua-driver'),
    'args':列表字段(字符串字段(),默认值=['mcp']),
    'toolCallTimeoutMs':数字字段(最小=1),
    'reconnect':复合类型字段({
        'enabled':布尔字段(),
        'initialDelayMs':数字字段(最小=1),
        'maxDelayMs':数字字段(最小=1),
        'maxAttempts':整数字段(最小=1),
    }),
})

class 计算机操作_cua驱动_mcp插件:
    '初始连接或发现失败则抛出并回滚'
    依赖=['computerUse','tools']
    Config=配置

    def __init__(自身,上下文,配置值=None):
        '记下上下文与原始配置'
        自身.上下文=上下文
        自身.配置值=配置值

    def 初始化(自身):
        上下文=自身.上下文
        配置值=自身.配置值
        连接={
            'command':配置值['command'],
            'args':配置值['args'],
            'reconnect':配置值['reconnect'],
            'transport':'stdio',
            'serverName':'cua-driver-mcp',
            'failOnStartupError':True,
        }
        if 配置值.get('toolCallTimeoutMs') is not None:
            连接['toolCallTimeoutMs']=配置值['toolCallTimeoutMs']
        子插件=None
        def 连接寿命():
            '同一 effect 保序'
            nonlocal 子插件
            撤销=上下文.computerUse.登记(计算机操作提供方名('cua-driver-mcp'))
            子插件=上下文.启动插件(mcp客户端,连接)
            def 卸():
                '先子后登记'
                if hasattr(子插件,'dispose'):
                    子插件.dispose()
                撤销()
            return 卸
        上下文.副作用(连接寿命,'computer-use-cua-driver-mcp.connection')
        子插件.等待()#启动失败则抛出

default=计算机操作_cua驱动_mcp插件
