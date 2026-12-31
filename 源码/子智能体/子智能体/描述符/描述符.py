'''持久化子智能体描述符：入口校验一次，出口重新生成字典树。

描述符是落盘记录，dict 留在边界；包内以 frozen 数据类传递，
判别联合按模式分两个变体，消费方用 isinstance 分支。'''
from __future__ import annotations
lazy from dataclasses import dataclass as 数据类
lazy from ....工具.值 import json值工具,解析数据类,字段
lazy from ..异常 import 子智能体描述符错误

子智能体描述符版本=3
描述符公共键=('version','mode','provider','label')
一次性描述符键=frozenset(描述符公共键)
可续运行描述符键=frozenset(描述符公共键+('agentProvider','agentModel','agentReasoningEffort','persona','toolFilter'))
工具过滤键=frozenset(('allow','deny'))

@解析数据类(错误=子智能体描述符错误)
class 工具过滤:
    '恢复时再应用的子工具作用域。没给的那一侧是 None'
    允许:tuple[str,...]|None=字段(键名='allow',默认值=None)
    拒绝:tuple[str,...]|None=字段(键名='deny',默认值=None)

    def __post_init__(自身):
        '两侧都缺则拒绝'
        if 自身.允许 is None and 自身.拒绝 is None:
            raise 子智能体描述符错误('持久化子智能体描述符的 toolFilter 必须声明 allow 和/或 deny')

    @classmethod
    def 从原始(类,记录:dict)->工具过滤:
        '校验持久化工具过滤记录；两侧都缺则拒绝'
        return 类.解析(记录)

@解析数据类(错误=子智能体描述符错误)
class 一次性子智能体描述符:
    '其跑结束后不能冷恢复的有会话子智能体'
    提供方:str=字段(键名='provider')
    标签:str|None=字段(键名='label',默认值=None)
    版本:int=字段(键名='version',固定为=子智能体描述符版本)
    模式:str=字段(键名='mode',固定为='one-shot')


@解析数据类(错误=子智能体描述符错误)
class 可续运行子智能体描述符数据:
    '已声明组合支持冷恢复的有会话子智能体'
    提供方:str=字段(键名='provider')
    标签:str=字段(键名='label')
    智能体提供方:str|None=字段(键名='agentProvider',默认值=None)
    智能体模型:str|None=字段(键名='agentModel',默认值=None)
    推理力度:str|None=字段(键名='agentReasoningEffort',默认值=None)
    人设:str|None=字段(键名='persona',默认值=None)
    过滤:工具过滤|None=字段(键名='toolFilter',默认值=None)
    版本:int=字段(键名='version',固定为=子智能体描述符版本)
    模式:str=字段(键名='mode',固定为='continuable')


子智能体描述符数据=一次性子智能体描述符 | 可续运行子智能体描述符数据

@数据类(frozen=True)
class 一次性子智能体描述符输入:
    '一次性子体耐久身份的输入'
    提供方:str
    标签:str|None=None

    def 成描述符(自身)->一次性子智能体描述符:
        '转成耐久描述符'
        return 一次性子智能体描述符(自身.提供方,自身.标签)

@数据类(frozen=True)
class 可续运行子智能体描述符输入:
    '可续运行子体耐久身份与可恢复组合的输入'
    提供方:str
    标签:str
    智能体提供方:str|None=None
    智能体模型:str|None=None
    推理力度:str|None=None
    人设:str|None=None
    过滤:工具过滤|None=None

    def 成描述符(自身)->可续运行子智能体描述符数据:
        '转成耐久描述符'
        return 可续运行子智能体描述符数据(
            自身.提供方,自身.标签,自身.智能体提供方,自身.智能体模型,
            自身.推理力度,自身.人设,自身.过滤,
        )

子智能体描述符输入=一次性子智能体描述符输入 | 可续运行子智能体描述符输入

class 子智能体描述符工具:
    '持久化描述符的读取、校验、快照与还原'
    @staticmethod
    def 解析(记录:dict)->子智能体描述符数据|None:
        '为当前运行时校验一份持久化描述符载荷。版本不认识时返回 None'
        if not isinstance(记录,dict):
            raise 子智能体描述符错误('持久化子智能体描述符的载荷必须是对象')
        版本=记录['version'] if 'version' in 记录 else None
        if not isinstance(版本,(int,float)) or isinstance(版本,bool):
            raise 子智能体描述符错误('持久化子智能体描述符的 version 必须是数字')
        #不是当前版本就无法分类，不抛
        if 版本!=子智能体描述符版本:
            return None
        模式=记录['mode'] if 'mode' in 记录 else None
        if 模式!='one-shot' and 模式!='continuable':
            raise 子智能体描述符错误('持久化子智能体描述符的 mode 必须是 "one-shot" 或 "continuable"')
        if 模式=='one-shot':
            return 子智能体描述符工具.解析一次性(记录)
        return 子智能体描述符工具.解析可续运行(记录)

    @staticmethod
    def 解析一次性(记录:dict)->一次性子智能体描述符:
        '一次性描述符只展开可选标签'
        return 一次性子智能体描述符.解析(记录)

    @staticmethod
    def 解析可续运行(记录:dict)->可续运行子智能体描述符数据:
        '可续运行描述符补上人设、推理力度与工具过滤'
        return 可续运行子智能体描述符数据.解析(记录)

    @staticmethod
    def 解析输入(记录:dict)->子智能体描述符输入:
        '把请求侧的描述符输入字典解析成输入对象；只在这里读一次键'
        模式=记录['mode']
        if 模式=='one-shot':
            return 一次性子智能体描述符输入(
                记录['provider'],
                记录['label'] if 'label' in 记录 else None,
            )
        if 模式!='continuable':
            raise 子智能体描述符错误('子智能体描述符输入的 mode 必须是 "one-shot" 或 "continuable"')
        过滤=None if 'toolFilter' not in 记录 else 工具过滤.解析(记录['toolFilter'])
        return 可续运行子智能体描述符输入(
            记录['provider'],记录['label'],
            记录['agentProvider'] if 'agentProvider' in 记录 else None,
            记录['agentModel'] if 'agentModel' in 记录 else None,
            记录['agentReasoningEffort'] if 'agentReasoningEffort' in 记录 else None,
            记录['persona'] if 'persona' in 记录 else None,
            过滤,
        )

    @staticmethod
    def 快照(描述符:子智能体描述符数据)->object:
        '把描述符压成无损 JSON 载荷交给会话日志'
        try:
            return json值工具.快照json值(描述符.转字典())
        except ValueError:
            raise 子智能体描述符错误('子智能体描述符不能无损序列化为 JSON') from None

    @staticmethod
    def 还原(事件列表:list)->子智能体描述符数据|None:
        '把持久化子日志还原成受支持的描述符。第一条 subagent/descriptor 说了算'
        for 候选 in 事件列表:
            if 候选.类型!='subagent/descriptor':
                continue
            return 子智能体描述符工具.解析(候选.数据)
        return None
