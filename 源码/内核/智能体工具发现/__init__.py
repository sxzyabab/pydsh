'按组合声明模型看见工具的方式。native 发全部工具，其余只发 run_code'
from ...依赖.schemastery import 枚举字段

配置模式={
    'mode':枚举字段('native','ptc',可空=False),
}

class 智能体工具发现插件:
    'native 当场声明。ptc 要等运行时出现，否则这条预设会被报成不可用'
    依赖=['tools']
    Config=配置模式

    def __init__(自身,上下文,配置值):
        '记下上下文与原始配置'
        自身.上下文=上下文
        自身.配置值=配置值

    def 初始化(自身):
        'native 当场呈现，ptc 等到 ptcRuntime 再呈现'
        上下文=自身.上下文
        配置=自身.配置值
        模式值=配置['mode']
        if 模式值=='native':
            上下文.tools.呈现为('native')
            return
        def 运行时就绪(运行时上下文,*位置参数):
            运行时上下文.tools.呈现为(模式值)
        上下文.依赖启动(['ptcRuntime'],运行时就绪)

__all__=('配置模式','智能体工具发现插件')

default=智能体工具发现插件
