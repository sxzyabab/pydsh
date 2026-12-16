from ...依赖.schemastery import 字典字段,字符串字段

__all__=['子智能体_spawn_in_process插件']

配置=字典字段(字典结构={'providerName':字符串字段(默认值='spawn')})

class 进程内启动提供方:
    '新鲜子体；不继承父对话'
    def __init__(自身,提供方名):
        '记下提供方名与能力'
        自身.名称=提供方名
        自身.能力={'agentOptions':True,'outputSchema':True,'depthLimit':True,'toolFilter':True,'persona':True}
        自身.继承父上下文=False

    def 准备可续运行(自身,请求=None):
        '准备可续运行规格。请求为 dict'
        return {}#无可续运行种子

class 子智能体_spawn_in_process插件:
    '加载 spawn 提供方。配置为 dict'
    依赖=['subagents']
    Config=配置

    def __init__(自身,上下文,配置值=None):
        '记下上下文与原始配置'
        自身.上下文=上下文
        自身.配置值=配置值

    def 初始化(自身):
        上下文=自身.上下文
        配置值=自身.配置值
        提供方名=配置值['providerName'] if 'providerName' in 配置值 else 'spawn'
        上下文.subagents.登记提供方(进程内启动提供方(提供方名))

default=子智能体_spawn_in_process插件
