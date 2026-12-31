'模型名录与模型目录快照的只读规格。外部字典只在各自的入口转换一次'
from __future__ import annotations
lazy from dataclasses import dataclass as 数据类
lazy from collections.abc import Callable as 可调用
lazy from typing import TYPE_CHECKING as 仅类型检查
lazy from ...工具.值 import 解析数据类,字段
lazy from ...模型后端.llm import 模型描述
if 仅类型检查:
    from ...依赖.cordis import 上下文
    from .目录 import 模型目录

__all__=[
    '力度规格','推理规格','模型规格','失败规格','提供方规格','选择规格',
    '选定成功','选定失败','目录规格','候选规格','力度选项规格','派生规格',
    '模型名录','模型选择份额','账号提供方标识','账号提供方显示名',
]

账号提供方标识='deepseek-account'
账号提供方显示名='DeepSeek 账号'


@解析数据类(错误=ValueError)
class 力度规格:
    '一档推理等级的标识、显示名与可选说明'
    标识:str=字段(键名='id')
    名称:str=字段(键名='name')
    描述:str|None=字段(键名='description',默认值=None)


@解析数据类(错误=ValueError)
class 推理规格:
    '一个模型的推理元数据。默认力度缺席时由提供方决定'
    等级列:tuple[力度规格,...]=字段(键名='efforts')
    默认力度:str|None=字段(键名='defaultEffort',默认值=None)

    @classmethod
    def 从模型推理(类,推理块:object)->推理规格:
        '把内核的模型推理信息收成推理规格'
        等级列=[]
        for 等级 in 推理块.力度列表:
            等级列.append(力度规格(
                标识=等级.标识,
                名称=等级.名称,
                描述=等级.描述,
            ))
        return 类(默认力度=推理块.默认力度,等级列=tuple(等级列))

    def 查力度名称(自身,力度:str)->str|None:
        '按力度标识查显示名。没有这一档时返回 None'
        for 等级 in 自身.等级列:
            if 等级.标识==力度:
                return 等级.名称
        return None


@解析数据类(错误=ValueError)
class 模型规格(模型描述):
    '目录里的一个模型。继承核心包的模型描述，只多一条推理'
    推理:推理规格|None=字段(键名='reasoning',默认值=None)


@解析数据类(错误=ValueError)
class 失败规格:
    '一个提供方的目录加载失败'
    标识:str=字段(键名='id')
    名称:str=字段(键名='name')
    消息:str=字段(键名='message')

    def 显示名(自身)->str:
        '账号提供方的目录名换成人类读法'
        if 自身.标识==账号提供方标识:
            return 账号提供方显示名
        return 自身.名称


@解析数据类(错误=ValueError)
class 提供方规格:
    '一个按提供方分组的模型列。模型列可以按这一轮查询过滤'
    标识:str=字段(键名='id')
    名称:str=字段(键名='name')
    模型列:tuple[模型规格,...]=字段(键名='models')

    def 显示名(自身)->str:
        '账号提供方的目录名换成人类读法'
        if 自身.标识==账号提供方标识:
            return 账号提供方显示名
        return 自身.名称


@解析数据类(错误=ValueError)
class 选择规格:
    '一条模型选择。力度缺席表示交给提供方默认'
    提供方:str=字段(键名='provider')
    模型:str=字段(键名='model')
    力度:str|None=字段(键名='reasoningEffort',默认值=None)

    @classmethod
    def 从原始(类,值:object)->选择规格:
        '把外部选择字典收成规格。reasoningEffort 缺席或为 None 时没有力度'
        if type(值) is not dict:
            raise TypeError('模型选择必须是 dict')
        原始力度=值['reasoningEffort'] if 'reasoningEffort' in 值 else None
        力度=None if 原始力度 is None else str(原始力度)
        return 类.解析({
            'provider':str(值['provider']),
            'model':str(值['model']),
            'reasoningEffort':力度,
        })

    def 路由键(自身)->tuple:
        '一条路由的查找键，不含力度'
        return (自身.提供方,自身.模型)

    def 同路由(自身,提供方:str,模型:str)->bool:
        '提供方与模型都相同就是同一条路由'
        return 自身.提供方==提供方 and 自身.模型==模型


@数据类(frozen=True)
class 选定成功:
    '一次模型选择提交成功的结局'


@数据类(frozen=True)
class 选定失败:
    '一次模型选择提交失败的结局。码是外部失败码，消息是失败说明'
    码:str|None
    消息:str

    def 是会话占用(自身)->bool:
        '失败码是不是会话正在被其他写者占用'
        return 自身.码=='session/writer-held'

    def 命令失败文本(自身)->str:
        '命令界面失败的说明文字。会话占用用完整中文说明'
        if 自身.是会话占用():
            return ('当前会话已被占用，可能是其他正在运行的 DSH 导致的'
                '（如其他 dsh web、桌面端），'
                '请退出其他正在运行的 DSH 后重试。')
        return str(自身.码)+': '+自身.消息

    def 吐司文本(自身)->str:
        '撰写卡片旁吐司的失败文字。非占用失败带模型操作失败前缀'
        if 自身.是会话占用():
            return 自身.命令失败文本()
        return '模型操作失败：'+str(自身.码)+': '+自身.消息


@数据类(frozen=True)
class 目录规格:
    '一份目录快照的只读规格。也是模型目录存储持有的快照'
    当前:选择规格|None=None
    待定:选择规格|None=None
    分组:tuple=()
    失败:tuple=()
    状态:str='idle'
    错误:str|None=None
    保留力度:str|None=None


@数据类(frozen=True)
class 候选规格:
    '目录里的一个可选模型，带所属分组与默认选择'
    所属分组:提供方规格
    模型:模型规格
    默认选择:选择规格


@数据类(frozen=True)
class 力度选项规格:
    '推理面板里的一行'
    选项键:str
    力度:str|None
    标签:str


@数据类(frozen=True)
class 派生规格:
    '一轮渲染要读的全部推导结果'
    候选列:tuple
    过滤:tuple
    可见:tuple
    活跃:int
    当前选择:候选规格|None
    推理:推理规格|None
    有效力度:str|None
    力度文:str|None
    力度选项:tuple
    是否忙碌:bool
    模型文:str
    触发文:str
    触发读法:str
    显示搜索:bool


@解析数据类(错误=ValueError)
class 模型名录:
    '当前 Host 代际的一份模型名录：默认选择、可路由提供方、分组与失败'
    默认选择:选择规格=字段(键名='default')
    可路由提供方:tuple[str,...]=字段(键名='routableProviders')
    分组:tuple[提供方规格,...]=字段(键名='groups')
    失败:tuple[失败规格,...]=字段(键名='failures')

    @classmethod
    def 从上下文(类,上下文:上下文,默认选择:object=None)->模型名录:
        '把内核 LLM 注册表投影成名录。提供方摘要与默认选择只在入口按字典读一次'
        if 默认选择 is None:
            默认选择=上下文.agentDefaultModel.当前选择()
            默认选择规格=选择规格(默认选择.提供方,默认选择.模型,默认选择.推理力度)
        else:
            默认选择规格=选择规格.从原始(默认选择)
        可路由提供方=[]
        分组列=[]
        失败列=[]
        for 提供方 in 上下文.llm.列出提供方():
            标识=提供方['id']
            名称=提供方['name']
            可路由提供方.append(标识)
            try:
                模型列=[]
                for 模型 in 上下文.llm.列出模型(标识):
                    解析=上下文.llm.解析模型信息(标识,模型.标识)
                    推理=None
                    if 解析.推理 is not None:
                        推理=推理规格.从模型推理(解析.推理)
                    模型列.append(模型规格(
                        提供方=标识,
                        标识=模型.标识,
                        名称=模型.名称,
                        描述=模型.描述,
                        输入模态=模型.输入模态,
                        智力=解析.智力,
                        价位=解析.价位,
                        推理=推理,
                    ))
                if len(模型列)>0:
                    分组列.append(提供方规格(
                        标识=标识,
                        名称=名称,
                        模型列=tuple(模型列),
                    ))
            except (OSError,ValueError,TypeError,KeyError,AttributeError) as 错误:
                失败列.append(失败规格(标识=标识,名称=名称,消息=str(错误)))
        return 类(
            默认选择=默认选择规格,
            可路由提供方=tuple(可路由提供方),
            分组=tuple(分组列),
            失败=tuple(失败列),
        )


class 模型选择份额:
    '撰写器模型座位这一轮的外部输入。带目录与回调，不收成冻结值对象'

    def __init__(自身,可用:bool,锁定:bool,目录:模型目录,加载目录:可调用,选定模型:可调用):
        '照存这一轮的开关、目录与动作'
        自身.可用=可用
        自身.锁定=锁定
        自身.目录=目录
        自身.加载目录=加载目录
        自身.选定模型=选定模型

    @classmethod
    def 从属性(类,属性:object)->模型选择份额:
        '把槽位份额字典收成份额。available 与 locked 只有 True 才算真，目录、load、select 必须有'
        if type(属性) is not dict:
            raise TypeError('模型选择份额必须是 dict')
        for 键名 in ('目录','load','select'):
            if 键名 not in 属性 or 属性[键名] is None:
                raise ValueError('模型选择份额缺少 '+键名)
        return 类(
            可用='available' in 属性 and 属性['available'] is True,
            锁定='locked' in 属性 and 属性['locked'] is True,
            目录=属性['目录'],
            加载目录=属性['load'],
            选定模型=属性['select'],
        )
