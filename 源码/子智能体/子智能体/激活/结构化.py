'''结构化输出：作用域捕获工具、指引与两阶段提交。

这里的状态都挂在一次子执行上，带执行元数据与回调，属于可变运行态，不做值包装。'''
from __future__ import annotations
from collections.abc import Callable as 可调用
from typing import TYPE_CHECKING as 仅类型检查
from dataclasses import dataclass as 数据类
from ....内核.工具 import 模式校验工具
from ....内核.工具 import 工具参数错误
if 仅类型检查:
    from ....依赖.cordis import 上下文
    from ....内核.工具 import 工具执行

__all__=['结构化输出工具','结构化输出指令','结构化捕获']

@数据类
class 结构化暂存条目:
    '本执行暂存下来的捕获值，等它自己那条权威结果确认'
    执行:object
    参数:object

@数据类
class 结构化待定:
    '嵌套捕获，等外层传输的结果再提交'
    父令牌:object
    待定值:object

@数据类
class 已捕获值:
    '权威结果接受后的最终值'
    内容:object

结构化输出工具='structured_output'#模型必须调用的工具名
结构化输出指令=(
    '当你有最终答案时，必须调用 '
    +'`'+结构化输出工具+'` 工具来报告，参数必须与它的参数模式完全一致。'
    +'不要用纯文本答案结束：只有这次工具调用才算你的结果。'
)

class 结构化捕获:
    '一次子执行的两阶段提交：本执行暂存、外层传输待定、权威结果'
    def __init__(自身):
        '初始没有暂存、待定与已捕获'
        自身.暂存={}
        自身.待定=None
        自身.已捕获=None

    def 接受输入(自身)->bool:
        '从暂存到最终结果期间输入关闭'
        return len(自身.暂存)==0 and 自身.待定 is None and 自身.已捕获 is None

    def 读取捕获(自身)->已捕获值|None:
        '已接受的值；还没有则为 None'
        return 自身.已捕获

    def 守卫(自身,执行元数据:工具执行)->str|None:
        '捕获之后拒绝后续调用'
        if 自身.已捕获 is None and 自身.待定 is None:
            return None
        return '结构化输出已经记录：本次运行已完成，因此不执行 `'+str(执行元数据.工具名)+'`'

    def 结果到达(自身,派发对象:object,执行元数据:工具执行,结果:dict):
        '权威 tools/result 成功后才提交捕获'
        名=执行元数据.工具名
        是错误=结果['isError']
        if 名==结构化输出工具:
            条目=自身.暂存.pop(id(执行元数据),None)
            if 条目 is None or 是错误:
                return
            父=执行元数据.父令牌
            if 父 is None:
                if 自身.已捕获 is None:
                    自身.已捕获=已捕获值(条目.参数)
            elif 自身.已捕获 is None and 自身.待定 is None:
                自身.待定=结构化待定(父,条目.参数)
            return
        if 自身.待定 is None or 自身.待定.父令牌 is not 执行元数据.令牌:
            return
        条目=自身.待定
        自身.待定=None
        if 是错误:
            return
        if 自身.已捕获 is None:
            自身.已捕获=已捕获值(条目.待定值)

    def 造执行(自身,模式:dict,可以完成:可调用)->可调用:
        '造结构化输出工具的执行入口：校验参数、确认可以完成，再按本执行暂存并结束本轮'
        def 执行(参数:object,执行元数据:工具执行)->dict:
            '工具执行入口'
            违规=模式校验工具.校验值(模式,参数)
            if len(违规)>0:
                raise 工具参数错误(违规)#模型在同一回合内重试
            if not 可以完成():
                raise 工具参数错误(['提交结构化输出之前，先等所有已委托的子任务结束，并处理待处理消息。'])
            自身.暂存[id(执行元数据)]=结构化暂存条目(执行元数据,参数)#先暂存，等权威结果再提交
            执行元数据.终止本轮()
            return {'recorded':True}
        return 执行

    @classmethod
    def 附着(类,子上下文:上下文,模式:dict,可以完成:可调用)->结构化捕获:
        '在创建窗口给子体挂上作用域捕获工具、指引与终态守卫。子体拆除会卸掉登记'
        捕获=类()

        def 渲染记录(_参数:object,_值:object)->list:
            '渲染已记录'
            return [{'type':'text','text':'已记录结构化输出。'}]

        #工具、指引和守卫在创建窗口一次挂上
        子上下文.tools.登记({
            'name':结构化输出工具,
            'description':(
                '报告你的最终结构化结果。答案完整时恰好调用一次；'
                +'参数必须与此工具的参数模式完全一致。'
            ),
            'parameters':dict(模式),
            'output':{
                'schema':{
                    'type':'object',
                    'properties':{'recorded':{'type':'boolean','const':True}},
                    'required':['recorded'],
                    'additionalProperties':False,
                },
                'render':渲染记录,
            },
            'execute':捕获.造执行(模式,可以完成),
        })
        子上下文.systemPrompt.段落({
            'name':'tool:'+结构化输出工具,
            'order':子上下文.systemPrompt.获取段落顺序('STRUCTURED_OUTPUT'),
            'text':结构化输出指令,
        })
        子上下文.tools.守卫(捕获.守卫)
        #登记完成后才听权威结果
        子上下文.监听('tools/result',捕获.结果到达)
        return 捕获
