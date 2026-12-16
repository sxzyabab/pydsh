'文件系统带隔离时的变更政策与拒绝标记映射'
from ..文件系统 import 文件系统错误,沙箱拒绝
from ...沙盒.沙盒 import 沙箱拒绝标记
from .异常 import 错误

class 变更政策:
    '有隔离时取出 sandboxPolicy，拒绝换成带模式的标记。'
    def __init__(自身,上下文):
        '有沙箱模式却没有 sandboxPolicy 时，插件不能加载'
        沙箱模式=上下文.fs.沙箱模式
        if 沙箱模式 is None:
            自身.政策=None
        else:
            自身.政策=上下文.获取服务('sandboxPolicy',False)
        if 沙箱模式 is not None and 自身.政策 is None:
            raise 错误('tool-str-replace-editor：文件系统有隔离，但没有 sandboxPolicy')

    def 解析(自身,执行上下文):
        '本次运行的沙箱策略。没有策略服务时为 None。agent 只在这里读'
        if 自身.政策 is None:
            return None
        智能体=执行上下文.智能体
        if 智能体 is None:
            return 自身.政策.解析({})
        return 自身.政策.解析({'session':智能体.session})

    def 映射错误(自身,异常,政策):
        '沙箱拒绝换成带 mode 标记的同类错误。mode 只在这里读'
        if not isinstance(异常,沙箱拒绝):
            return 异常
        补救=沙箱拒绝(沙箱拒绝标记(政策.模式))
        补救.__cause__=异常
        return 补救

    def 写回(自身,上下文,目标,之后,版本,沙箱政策,执行上下文):
        '''带版本守卫写回改过的文本，并广播观察。

        replaceIfVersion 让「读之后被别人改了」变成明确失败，而不是静默覆盖
        '''
        try:
            结果=上下文.fs.写文本(目标,之后,{'kind':'replaceIfVersion','version':版本},沙箱政策)
        except 文件系统错误 as 异常:
            raise 自身.映射错误(异常,沙箱政策)
        上下文.广播('fs/observed',目标,{'kind':'present','version':结果['version']},执行上下文)
        return '文件 '+目标['displayPath']+' 已成功编辑。'

    def 创建(自身,上下文,目标,内容,沙箱政策,执行上下文):
        '以 createIfAbsent 意图写新文件。目标已存在时文件系统会拒绝'
        def 默认写意图(*_位置参数):
            '没有监听器时只允许新建'
            return {'kind':'createIfAbsent'}
        意图=上下文.链式拦截('fs/write-intent',目标,执行上下文,默认写意图)
        try:
            结果=上下文.fs.写文本(目标,内容,意图,沙箱政策)
        except 文件系统错误 as 异常:
            raise 自身.映射错误(异常,沙箱政策)
        上下文.广播('fs/observed',目标,{'kind':'present','version':结果['version']},执行上下文)
        return '已成功创建新文件：'+目标['displayPath']
