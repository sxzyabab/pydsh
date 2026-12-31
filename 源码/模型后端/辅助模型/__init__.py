'''独立的任务偏好：主模型之外共用一个辅助模型。

会话标题、翻译、时间线报告默认走共用的辅助模型；自动审查默认走主模型。
任务之间不能互相引用。'''
from __future__ import annotations
lazy from collections.abc import Callable as 可调用
lazy from typing import TYPE_CHECKING as 仅类型检查
lazy from dataclasses import dataclass as 数据类
lazy from ...依赖.cordis import 服务
lazy from pydantic import BaseModel,ConfigDict,Field,field_validator
lazy from ...模型后端.llm import 语言模型错误
lazy from .偏好 import 精确路由模式, 推理力度模式, 槽位前缀, 路由
lazy from .类型 import 任务声明, 任务偏好
if 仅类型检查:
    from ...依赖.cordis import 上下文

__all__=[
    '辅助模型插件','辅助模型错误','辅助模型槽位','任务声明','任务偏好','辅助模型配置',
    '槽位前缀','自动候选默认值','辅助模型工具',
]

自动候选默认值=(
    {'provider':'deepseek-account','model':'deepseek-flash'},
    {'provider':'deepseek-official','model':'deepseek-flash'},
)

class 辅助模型配置(BaseModel):
    '配置档偏好与自动候选。未知键拒绝'
    model_config=ConfigDict(extra='forbid',populate_by_name=True,frozen=True,arbitrary_types_allowed=True)
    模型:object=Field(None,alias='model',description='automatic 或一对提供方与模型的精确路由')
    推理力度:str|None=Field(None,alias='reasoningEffort',min_length=1,description='省略交给任务的继承政策')
    候选:tuple=Field(自动候选默认值,alias='candidates',description='自动路由的候选顺序，每项是提供方与模型')

    @field_validator('模型')
    @classmethod
    def 核对模型(类,待验:object)->object:
        '只接受 automatic 或带 provider 与 model 的对象'
        if 待验 is None or 待验=='automatic':
            return 待验
        if not isinstance(待验,dict) or not isinstance(待验.get('provider'),str) or not isinstance(待验.get('model'),str):
            raise ValueError('model 必须是 automatic 或带 provider 与 model 的对象')
        return 待验

    @field_validator('候选')
    @classmethod
    def 核对候选(类,待验:tuple)->tuple:
        '每一项都必须是带 provider 与 model 的对象'
        for 一项 in 待验:
            if not isinstance(一项,dict) or not isinstance(一项.get('provider'),str) or not isinstance(一项.get('model'),str):
                raise ValueError('candidates 的每一项都必须带 provider 与 model')
        return 待验


class 辅助模型错误(Exception):
    '缺少主模型，或同 id 的任务声明互相冲突'
    def __init__(自身,消息:str,码:str):
        '记下机器可路由的码'
        super().__init__(消息)
        自身.code=码
        自身.name='AuxiliaryModelError'


@数据类(frozen=True)
class 辅助选择:
    '一次捕获下来的选择。只有绑定适配器才知道支持哪些力度'
    路由:路由
    请求力度:str|None=None
    配置:可调用=None#把力度并进 prepareCall 控件


@数据类(frozen=True)
class 辅助模型槽位:
    '交给调用方的槽位。每次操作开始时解析一次'
    声明:任务声明
    解析:可调用


class 辅助模型工具:
    '辅助选择捕获与槽位绑定'
    @staticmethod
    def 捕获(声明:任务声明,目标:路由|None,力度:str|None,继承警告:可调用|None)->辅助选择:
        '把路由与力度收成一次选择'
        if 目标 is None:
            raise 辅助模型错误('请选择主模型，或设置辅助模型。','AUXILIARY_MODEL_UNAVAILABLE')
        def 配置(控件:dict,信息:object)->dict:
            '把力度并进 prepareCall 控件'
            等级=信息.推理
            if 力度 is not None:
                支持=等级.包含力度(力度) if 等级 is not None else False
                if 支持:
                    返回=dict(控件)
                    返回['reasoningEffort']=力度
                    return 返回
                消息=声明.标识+': '+目标.提供方+'/'+目标.模型+' 不支持推理力度 "'+力度+'"'
                if 继承警告 is None:
                    raise 语言模型错误(消息,'UNSUPPORTED_REASONING_EFFORT')
                继承警告(消息)
            最低=等级.默认力度 if (声明.默认力度=='lowest' and 等级 is not None) else None
            if 最低 is None:
                return 控件
            返回=dict(控件)
            返回['reasoningEffort']=最低
            return 返回
        return 辅助选择(目标,力度,配置)

    @staticmethod
    def 绑定槽位(上下文:上下文,任务:任务声明)->辅助模型槽位:
        '''为调用方的生命周期声明一个任务，交回跟着服务替换与偏好编辑走的槽位。

        没有加载服务的组合跟随主模型。'''
        已有=上下文.获取服务('auxiliaryModel',False)
        if 已有 is not None:
            已有.校验声明(任务)
            已有.登记声明(任务)
        最后一次警告=[None]
        def 警告(消息:str):
            if 最后一次警告[0]==消息:
                return
            最后一次警告[0]=消息
            上下文.日志.警告(消息)
        def 解析(主模型:object=None)->辅助选择:
            '解析这次操作要用的路由'
            服务=上下文.获取服务('auxiliaryModel',False)
            if 服务 is None:
                return 辅助模型工具.捕获(任务,主模型() if callable(主模型) else 主模型,None,None)
            if 任务.行标识 is not None and 任务.标识 not in 服务._偏好:
                警告('缺少或已停用 '+任务.设置键+' 行；改用声明的模型政策。')
            return 服务.选择(任务,警告,主模型)
        return 辅助模型槽位(任务,解析)


class 辅助模型插件(服务):
    '配置档偏好与活任务声明的持有者'
    依赖=['llm']
    Config=辅助模型配置

    def __init__(自身,上下文:上下文,配置值:辅助模型配置):
        '登记服务，清掉查询缓存在适配器或模型更新时'
        super().__init__(上下文,'auxiliaryModel')
        自身.配置=配置值
        自身._偏好={}#任务 id 到读取函数
        自身._任务={}#任务 id 到声明列表
        自身._查询缓存={}
        上下文.监听('llm/adapters-updated',自身._清缓存)
        上下文.监听('llm/models-updated',自身._清缓存)

    def _清缓存(自身,*位置参数:object):
        '适配器或模型变了，旧的查询结果作废'
        自身._查询缓存.clear()

    def 列出(自身)->list:
        '按声明顺序列出活任务元数据，不查询任何提供方'
        结果=[]
        for 声明列表 in 自身._任务.values():
            结果.append(声明列表[0])
        return 结果

    def 预览自动(自身,目录:dict)->object:
        '''按已加载的提供方清单预览 automatic，不联系提供方。

        目录是提供方到模型 id 列表的映射；某提供方查询失败时值为 None。
        交回第一条候选、候选耗尽后的 'primary'，或查询受阻时的 None。'''
        for 候选 in 自身.配置.候选:
            清单=目录.get(候选['provider'])
            if 清单 is None:
                return None
            if any(项['id']==候选['model'] for 项 in 清单):
                return 候选
        return 'primary'

    def 登记偏好(自身,任务:str,读取:可调用)->可调用:
        '挂上一条独立配置的偏好行。任务可以先于或后于它加载'
        if 任务 in 自身._偏好:
            raise 辅助模型错误('任务 "'+任务+'" 的偏好重复登记','AUXILIARY_TASK_CONFLICT')
        自身._偏好[任务]=读取
        def 拆除():
            自身._偏好.pop(任务,None)
        return 拆除

    def _校验声明(自身,任务:任务声明):
        '同 id 的声明必须一致，否则在加载时失败'
        已有=自身._任务.get(任务.标识)
        if 已有 is None or len(已有)==0:
            return
        首个=已有[0]
        if 首个.去掉行标识()!=任务.去掉行标识():
            raise 辅助模型错误('辅助任务 "'+任务.标识+'" 的声明互相冲突','AUXILIARY_TASK_CONFLICT')

    def 登记声明(自身,任务:任务声明)->可调用:
        '登记一条活声明，交回拆除器'
        自身._校验声明(任务)
        列表=自身._任务.get(任务.标识)
        if 列表 is None:
            列表=[]
            自身._任务[任务.标识]=列表
        列表.append(任务)
        自身._通知变化()
        def 拆除():
            if 任务 not in 列表:
                return
            列表.remove(任务)
            if len(列表)==0:
                自身._任务.pop(任务.标识,None)
            自身._通知变化()
        return 拆除

    def _通知变化(自身):
        '活任务声明变了就广播'
        自身.ctx.广播('auxiliary-model/changed')

    def 选择(自身,任务:任务声明,警告:可调用,主模型:object=None)->辅助选择:
        '按偏好、共用默认与主模型依次解析一次路由'
        偏好=自身._偏好[任务.标识]() if 任务.标识 in 自身._偏好 else None
        来源=任务.默认模型 if 偏好 is None or 偏好.模型 is None else 偏好.模型
        if isinstance(来源,dict):
            选择值=来源
        elif 来源=='auxiliary':
            选择值=自身.配置.模型
        else:
            选择值='automatic'#primary 与未声明都回落主模型
        继承=(来源=='auxiliary' and 任务.默认力度=='inherit'
            and (偏好 is None or 偏好.推理力度 is None))
        if 继承:
            力度=自身.配置.推理力度
        else:
            力度=None if 偏好 is None else 偏好.推理力度
        def 选路由(路由值:路由|None)->辅助选择:
            return 辅助模型工具.捕获(任务,路由值,力度,警告 if 继承 else None)
        if isinstance(选择值,dict):
            return 选路由(路由(选择值['provider'],选择值['model']))
        if 选择值=='automatic':
            for 候选 in 自身.配置.候选:
                if 自身._在目录中(候选['provider'],候选['model']):
                    return 选路由(路由(候选['provider'],候选['model']))
        主=主模型() if callable(主模型) else 主模型
        return 选路由(主)

    def _在目录中(自身,提供方:str,模型:str)->bool:
        '这条精确路由是否已被某个适配器列出'
        键=(提供方,模型)
        if 键 in 自身._查询缓存:
            return 自身._查询缓存[键]
        try:
            信息=自身.ctx.llm.解析模型信息(提供方,模型)
        except Exception:
            结果=False
        else:
            结果=信息 is not None
        自身._查询缓存[键]=结果
        return 结果


default=辅助模型插件
