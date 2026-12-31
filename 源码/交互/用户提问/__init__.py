'''向人提问。包外传入的请求在入口收成对象，当前唯一的界面提供方负责把答案收回来'''
from __future__ import annotations
lazy from collections.abc import Callable as 可调用
lazy from typing import TYPE_CHECKING as 仅类型检查
lazy from dataclasses import dataclass as 数据类
lazy from ...依赖.cordis import 服务
lazy from . import 异常
lazy from .异常 import 用户提问错误,提问参数非法,用户取消提问,委托调用方不可提问
if 仅类型检查:
    from ...依赖.cordis import 上下文

__all__=['用户提问错误','提问参数非法','用户取消提问','委托调用方不可提问','用户提问插件','提问请求','提问题目']

################################ 提问意图 ################################

@数据类(frozen=True)
class 提问意图:
    '''一道声明了呈现意图的提问，连同核对它要用的本题选项标签与细节。

    意图种类是线协议原样，线协议允许后续再加种类，不认识的界面按通用选项列表呈现，
    所以本服务不为种类分变体：两种已知种类在这里走同一条核对，没见过的种类照旧放行。
    批准标签是本题选项里表示同意的那一个；细节是它要复查的正文。
    没有意图的提问不构造这一类，题干、眉题、多选与选项说明只由提供方读原载荷。'''
    编号:str
    种类:str
    批准标签:str|None
    选项标签:tuple
    细节:str|None

    @classmethod
    def 从原始(类,题目:dict)->提问意图|None:
        '线协议的一道提问。没有意图时交回空，这道题不必核对'
        原始意图=题目['intent'] if 'intent' in 题目 else None
        if 原始意图 is None:
            return None
        编号=题目['id']
        种类=原始意图['kind']
        批准标签=原始意图['approve'] if 'approve' in 原始意图 else None
        原始选项=题目['options'] if 'options' in 题目 else None
        选项标签=() if 原始选项 is None else tuple(选项['label'] for 选项 in 原始选项)
        细节=题目['detail'] if 'detail' in 题目 else None
        return 类(编号,种类,批准标签,选项标签,细节)

    def 核对(自身):
        '''批准标签要有对应选项，并且要带上被复查的正文。
        不通过就抛 提问参数非法：改请求就能过。'''
        if not any(标签==自身.批准标签 for 标签 in 自身.选项标签):
            raise 提问参数非法(
                f'问题 {自身.编号} 声明的意图 {自身.种类} 的批准标签 '
                f'{自身.批准标签!r} 没有对应任何一个选项')
        if 自身.细节 is None:
            raise 提问参数非法(
                f'问题 {自身.编号} 声明了意图 {自身.种类}，但没有它要复查的细节')

@数据类(frozen=True)
class 提问题目:
    '一道交给提供方的提问。原始字典留给提供方读题干与选项'
    编号:str
    原始:dict

@数据类(frozen=True)
class 提问请求:
    '一次向人提问。问题列表与可选智能体'
    问题:tuple
    智能体:object=None

    @classmethod
    def 从原始(类,请求:object)->提问请求:
        '从调用方交来的字典收成请求'
        if type(请求) is not dict:
            raise 提问参数非法('提问请求必须是对象')
        问题列表=请求['questions'] if 'questions' in 请求 else None
        if 问题列表 is None:
            问题列表=()
        题目们=[]
        for 题目 in 问题列表:
            编号=题目['id'] if type(题目) is dict and 'id' in 题目 else ''
            题目们.append(提问题目(编号,题目))
        智能体=请求['agent'] if 'agent' in 请求 else None
        return 类(tuple(题目们),智能体)

################################ 服务 ################################

class 用户提问插件(服务):
    '一个活动界面提供方，加上 ask'
    可选依赖=['agents']#核对调用方要在线注册表；缺了这条问答就拒绝

    def __init__(自身,上下文:上下文):
        '以 userQuestions 名安装'
        super().__init__(上下文,'userQuestions')
        自身.提供方=None

    def 登记提供方(自身,提供方:object)->object:
        '登记唯一提供方，返回拆除器。再登记第二个直接拒绝'
        def 安装提供方()->可调用:
            '占用提供方位置，交回清空它的拆除器'
            if 自身.提供方 is not None:
                raise 用户提问错误('用户提问提供方只能登记一次')
            自身.提供方=提供方
            def 拆除提供方():
                '清空提供方位置'
                自身.提供方=None
            return 拆除提供方
        return 自身.ctx.副作用(安装提供方,'userInteraction.registerProvider()')

    def 核对调用方(自身,智能体:object):
        '调用方必须仍是注册表里的那个对象，并且是运行时根'
        注册表=自身.ctx.获取服务('agents',False)
        if 注册表 is None or 注册表.获取(智能体.id) is not 智能体:
            raise 用户提问错误(
                '提供了智能体时，人工交互需要的是那个仍在活动的精确调用方')
        if not any(运行时根 is 智能体 for 运行时根 in 注册表.诸根()):
            raise 委托调用方不可提问(
                '调用方智能体归另一个活动智能体所有时，人工交互不可用；'
                '把尚未解决的问题或决定写进子智能体的最终结果')

    def 提问(自身,请求:提问请求)->object:
        """向活动提供方提问并等人类回答。
        请求在入口收成 提问请求：问题列表必填，智能体可缺。
        带了智能体时，只有精确存活的运行时根能问到人。
        等待、取消与超时都由提供方定：它取消时抛 用户取消提问，本服务不接也不转。
        """
        问题列表=请求.问题
        if 问题列表 is None or len(问题列表)==0:
            raise 提问参数非法('ask_user_question 至少需要一个问题')
        智能体=请求.智能体
        if 智能体 is not None:
            自身.核对调用方(智能体)
        for 题目 in 问题列表:
            意图=提问意图.从原始(题目.原始)
            if 意图 is not None:
                意图.核对()
        if 自身.提供方 is None:
            raise 用户提问错误('没有登记任何用户提问提供方')
        return 自身.提供方.提问(请求)

default=用户提问插件
