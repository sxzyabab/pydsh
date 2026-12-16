'默认模型选择。每次读写都走当前这份配置'
from dataclasses import dataclass as 数据类
from ...依赖.cordis import 服务
from ...依赖.schemastery import 字符串字段
from ...模型后端.llm import 推理力度标识

__all__=('投影选择','智能体默认模型配置')

@数据类(frozen=True)
class 模型选择记录:
    '提供方与模型，力度缺席时组回的字典不含 reasoningEffort'
    提供方:object
    模型:object
    力度:object=None
    带力度:bool=False

    def 组字典(自身):
        '交给别的包前按原键组回'
        结果={'provider':自身.提供方,'model':自身.模型}
        if 自身.带力度:
            结果['reasoningEffort']=自身.力度
        return 结果

def 投影选择(设置):
    '收成提供方、模型和可选推理力度。力度会套上标识'
    带力度='reasoningEffort' in 设置 and 设置['reasoningEffort'] is not None
    return 模型选择记录(
        设置['provider'],设置['model'],
        推理力度标识(设置['reasoningEffort']) if 带力度 else None,
        带力度,
    ).组字典()

class 智能体默认模型配置(服务):
    '登记为 agentDefaultModel。配置数据在实例上，校验模式在类上'
    配置模式={
        'provider':字符串字段(可空=False),
        'model':字符串字段(可空=False),
        'reasoningEffort':字符串字段(),
    }
    Config=配置模式

    def __init__(自身,上下文,配置):
        '记下构造时的上下文。设置服务出现后关掉自动生成'
        super().__init__(上下文,'agentDefaultModel')
        自身.拥有上下文=上下文
        自身.配置=配置
        def 挂设置(子上下文):
            '设置服务出现后关掉自动生成'
            def 关掉自动生成():
                子上下文.settings.configure({'auto':False},上下文.纤程)
                def 不撤销():
                    return None
                return 不撤销
            子上下文.副作用(关掉自动生成,'agent-default-model: settings auto')
        上下文.依赖启动(['settings'],挂设置)

    def 当前选择(自身):
        '当前配置投影成的选择'
        return 投影选择(自身.配置)

    def 保存选择(自身,下一选择):
        '写回完整选择。没有配置编辑器时保持原组合'
        入口=自身.拥有上下文.纤程.插件配置
        if 入口 is None:
            return
        编辑器=自身.所属上下文.获取服务('configEditor')
        if 编辑器 is None:
            return
        段落={'provider':下一选择['provider'],'model':下一选择['model']}
        if 'reasoningEffort' in 下一选择 and 下一选择['reasoningEffort'] is not None:
            段落['reasoningEffort']=str(下一选择['reasoningEffort'])
        def 写出(当前,继承):
            return 段落
        编辑器.编辑(入口,写出)

default=智能体默认模型配置
