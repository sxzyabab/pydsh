'默认模型选择。每次读写都走当前这份配置'
from __future__ import annotations
lazy from typing import TYPE_CHECKING as 仅类型检查
lazy from pydantic import BaseModel,ConfigDict,Field
lazy from ...依赖.cordis import 服务
lazy from ...模型后端.llm import 标识构造工具
lazy from ...工具.值 import 解析数据类,字段
lazy from ...配置.配置 import 页面策略
if 仅类型检查:
    from ...依赖.cordis import 上下文
    from ...依赖.loader import 插件配置

__all__=('默认模型工具','模型选择记录','智能体默认模型配置','默认模型配置')


class 默认模型配置(BaseModel):
    '默认模型选择的部署配置。provider 与 model 必填，未知键拒绝'
    model_config=ConfigDict(extra='forbid',populate_by_name=True,frozen=True)
    provider:str=Field(min_length=1,description='模型提供方名')
    model:str=Field(min_length=1,description='模型名')
    reasoningEffort:str|None=Field(None,description='推理力度，省略交给提供方默认')

    def 转选择字典(自身)->dict:
        '收成模型选择记录认的线上字典'
        结果={'provider':自身.provider,'model':自身.model}
        if 自身.reasoningEffort is not None:
            结果['reasoningEffort']=自身.reasoningEffort
        return 结果

@解析数据类(错误=ValueError)
class 模型选择记录:
    '一条默认模型选择：提供方、模型与可选推理力度。没有力度时组出的字典不含该键'
    提供方:str=字段(键名='provider')
    模型:str=字段(键名='model')
    推理力度:str|None=字段(键名='reasoningEffort',默认值=None,校验=标识构造工具.推理力度标识)

class 默认模型工具:
    '默认模型选择的边界转换'

    @staticmethod
    def 投影选择(设置:dict)->模型选择记录:
        '本包唯一的边界转换：配置或选择字典收成值对象'
        return 模型选择记录.解析(设置)

class 智能体默认模型配置(服务):
    '登记为 agentDefaultModel。配置数据在实例上，校验模式在类上'
    Config=默认模型配置

    def __init__(自身,上下文:上下文,配置:默认模型配置):
        '记下拥有者上下文。设置服务出现后关掉自动生成'
        super().__init__(上下文,'agentDefaultModel')
        #包外取到的服务经调用方上下文壳转发，方法里的所属上下文会换成调用方，故另存拥有者
        自身.拥有上下文=上下文
        自身.配置=配置.转选择字典()
        def 挂设置(子上下文:上下文):
            '设置服务出现后关掉自动生成'
            def 关掉自动生成():
                '不交出拆除器：页面策略按拥有者纤程记账，不随这条副作用撤销'
                子上下文.settings.登记页面策略(页面策略(False),上下文.纤程)
            子上下文.副作用(关掉自动生成,'agent-default-model: settings auto')
        上下文.依赖启动(['settings'],挂设置)

    def 当前选择(自身)->模型选择记录:
        '当前配置投影成的选择'
        return 默认模型工具.投影选择(自身.配置)

    def 保存选择(自身,下一选择:模型选择记录):
        '写回完整选择。没有配置编辑器时保持原组合'
        入口:插件配置|None=自身.拥有上下文.纤程.插件配置#加载器挂上的条目，未跟踪时为空
        if 入口 is None:
            return
        编辑器:object|None=自身.所属上下文.获取服务('configEditor')#套壳后静态类型不是配置编辑器
        if 编辑器 is None:
            return
        段落=下一选择.转字典()
        def 写出(当前:dict,继承:dict)->dict:
            '整段替换：下一次选择就是完整段落，不继承旧值'
            return 段落
        编辑器.编辑(入口,写出)

default=智能体默认模型配置
