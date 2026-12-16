'''时间线失败。按调用方的处置分类。

缺省的那一类是改调用或改内容就能过，工具结果记 TIMELINE_INVALID_ARGUMENT。
持久化不可用和插件冲突是另外两种处置，码只在工具边界从类型映射'''
from ...模型后端.llm import harness错误

__all__=[
    '时间线错误','时间线持久化不可用','时间线插件冲突','记录无效',
    '时间线工具失败','收成时间线失败','包成工具失败',
]


class 时间线错误(Exception):
    '时间线失败的基类。消息写清这次为什么不行'

class 时间线持久化不可用(时间线错误):
    '没有耐久会话存储，存储已关闭，或这次落盘没有证明写到'

class 时间线插件冲突(时间线错误):
    '旧的独立时间线插件还启用着，两份不能同时挂'

class 记录无效(时间线错误,ValueError):
    '回放或校验时的一条记录对不上契约。折叠会留下原状态'


#持久化和插件冲突写在基类前面
_失败码表=(
    (时间线持久化不可用,'TIMELINE_PERSISTENCE'),
    (时间线插件冲突,'TIMELINE_PLUGIN_CONFLICT'),
    (时间线错误,'TIMELINE_INVALID_ARGUMENT'),
)


class 时间线工具失败(harness错误):
    '时间线失败在工具结果上的投影。name 保持 TimelineError'
    def __init__(自身,消息,码):
        '码来自领域类型'
        super().__init__(消息,码)
        自身.name='TimelineError'

def 取时间线失败码(错误):
    '把时间线失败映射成工具结果里的稳定码'
    for 类型,码 in _失败码表:
        if isinstance(错误,类型):
            return 码
    raise KeyError('没有登记工具边界的时间线失败类型：'+type(错误).__name__)

def 收成时间线失败(错误):
    '执行函数出口'
    if isinstance(错误,时间线错误):
        raise 时间线工具失败(str(错误),取时间线失败码(错误)) from 错误
    raise 错误

def 包成工具失败(函数):
    '登记工具时套上。领域失败换成带 name/code 的工具错误'
    def 执行(参数,执行上下文):
        '跑原来的执行函数，出口收成'
        try:
            return 函数(参数,执行上下文)
        except 时间线错误 as 错误:
            收成时间线失败(错误)
    return 执行
