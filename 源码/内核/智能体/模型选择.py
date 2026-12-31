from __future__ import annotations
lazy from collections.abc import Callable as 可调用
lazy from dataclasses import dataclass as 数据类
lazy from typing import TYPE_CHECKING as 仅类型检查
lazy from ...模型后端.llm import 消息工具,标识构造工具
lazy from ...会话.会话投影 import 投影定义
lazy from ...工具.值 import 解析数据类,字段
if 仅类型检查:
    from ...依赖.cordis import 上下文
    from ..会话 import 会话事件

__all__=('模型选择工具','模型选择持有','模型选择')

@解析数据类(错误=ValueError)
class 模型选择:
    '一条精确提供方与模型的会话选择，推理力度缺席时为 None'
    提供方:str=字段(键名='provider',最小长度=1)
    模型:str=字段(键名='model',最小长度=1)
    推理力度:str|None=字段(键名='reasoningEffort',默认值=None,校验=标识构造工具.推理力度标识)

    def 相同(自身,对方:模型选择|None)->bool:
        '两条选择的提供方、模型与力度是否都相同'
        if 对方 is None:
            return False
        return 自身.提供方==对方.提供方 and 自身.模型==对方.模型 and 自身.推理力度==对方.推理力度

    def 同一路由(自身,对方:模型选择)->bool:
        '提供方与模型都相同'
        return 自身.提供方==对方.提供方 and 自身.模型==对方.模型

    def 路由标签(自身,对方:模型选择)->str:
        '同提供方只写模型，否则写 提供方/模型'
        if 自身.提供方==对方.提供方:
            return 自身.模型
        return 自身.提供方+'/'+自身.模型


@解析数据类(错误=ValueError)
class 模型选择状态:
    '持久投影保存的最近请求选择与待生效选择'
    上次使用:模型选择|None=字段(键名='lastUsed',默认值=None)
    待定:模型选择|None=字段(键名='pending',默认值=None)


class 模型选择工具:
    '围绕模型选择比较、请求配置读取、选择箱安装与监听器挂接的操作'

    @staticmethod
    def 选择相同(选择一:模型选择|None,选择二:模型选择|None)->bool:
        '两条模型选择是否相同。二者为对象或 None'
        if 选择一 is 选择二:
            return True
        if 选择一 is None or 选择二 is None:
            return False
        return 选择一.相同(选择二)

    @staticmethod
    def 从请求配置(配置:dict)->模型选择:
        '请求头配置可能带额外键，只收提供方、模型与力度'
        字段={'provider':配置['provider'],'model':配置['model']}
        if 'reasoningEffort' in 配置 and 配置['reasoningEffort'] is not None:
            字段['reasoningEffort']=str(配置['reasoningEffort'])
        return 模型选择.解析(字段)

    @staticmethod
    def 选择持有(智能体:object)->模型选择持有:
        '取或安装这一智能体的模型选择箱。已安装过就直接交回'
        if hasattr(智能体,'模型选择'):
            现有持有=智能体.模型选择
            if 现有持有 is not None:
                return 现有持有
        上下文=智能体.ctx
        状态=上下文.sessionProjections.状态(智能体.session,'modelSelection')
        if 状态 is None:
            raise RuntimeError(f'agent {智能体.id}: 需要的 modelSelection 投影没有登记')
        当前=模型选择状态.解析(状态)
        持有=模型选择持有(当前.待定)
        模型选择工具.安装模型选择(上下文,持有)
        智能体.模型选择=持有
        return 持有

    @staticmethod
    def 安装模型选择(智能体上下文:上下文,持有:模型选择持有)->可调用:
        '把一份可变选择接到 Agent 作用域的提示词组装与请求路由'
        def 组装监听(派发对象:object,_组装:object,_上下文:object,下一步:可调用)->object:
            '组装时快照所选模型'
            所选=持有.当前
            组装结果=下一步()
            持有.组装时=所选
            if 所选 is None:
                return 组装结果
            结果=dict(组装结果)
            变量源=结果['variables'] if 'variables' in 结果 and 结果['variables'] is not None else {}
            变量=dict(变量源)
            变量['provider']=所选.提供方
            变量['model']=所选.模型
            结果['variables']=变量
            return 结果
        拆除组装=智能体上下文.监听('system-prompt/assemble',组装监听)

        def 请求监听(_载体:object,_载荷:object,下一步:可调用)->object:
            '请求时套用已捕获选择'
            已解析=下一步()
            所选=持有.组装时
            if 所选 is None:
                return 已解析
            去掉=dict(已解析)
            去掉.pop('reasoningEffort',None)
            去掉['provider']=所选.提供方
            去掉['model']=所选.模型
            if 所选.推理力度 is not None:
                去掉['reasoningEffort']=所选.推理力度
            return 去掉
        拆除请求=智能体上下文.监听('agent/request',请求监听)

        def 须知监听(派发对象:object,载荷:dict,下一步:可调用)->object:
            '提供方/模型变化时在下一步追加耐久通知'
            决定=下一步()
            if 决定['kind']=='reject':
                return 决定
            消息=决定['messages'] if 'messages' in 决定 else []
            步=载荷['step'] if 'step' in 载荷 else None
            入站=载荷['messages'] if 'messages' in 载荷 else []
            if len(消息)==0 and (步==1 or len(入站)>0):
                return 决定
            所选=持有.组装时
            智能体=载荷['agent']
            头=智能体.session.请求头()
            先前=None
            if 头 is not None and 'config' in 头 and 头['config'] is not None:
                先前=模型选择工具.从请求配置(头['config'])
            if 所选 is None or 先前 is None or 所选.同一路由(先前):
                return 决定
            结果=dict(决定)
            自=先前.路由标签(所选)
            至=所选.路由标签(先前)
            结果['messages']=list(消息)+[消息工具.创建用户消息({
                'content':[{
                    'type':'text',
                    'text':'[模型已切换：此点之前的助手回合由 '+自+' 生成；会话改用 '+至+' 继续]',
                }],
                'source':{
                    'kind':'model-selection',
                    'form':'notice',
                    'summary':消息工具.截上下文摘要(自+' → '+至),
                },
            })]
            return 结果
        拆除须知=智能体上下文.监听('agent/pre-step',须知监听,{'前置':True})

        def 拆除():
            '一并拆除三个监听器'
            拆除组装()
            拆除请求()
            拆除须知()
        return 拆除

    @staticmethod
    def 安装模型选择投影(上下文:上下文):
        '在 sessionProjections 注册 modelSelection 列。重复登记按版本冲突拒绝'
        def 初值模型选择()->dict:
            '投影初值。投影表仍按线协议键存'
            return 模型选择状态(None,None).转字典()
        def 应用模型选择投影(状态:dict,事件:会话事件)->dict:
            '按事件推进持久 modelSelection 状态。状态为投影表里的字典'
            当前=模型选择状态.解析(状态)
            种类=事件.类型
            if 种类=='model/selection':
                待定=None if 事件.数据 is None else 模型选择工具.从请求配置(事件.数据)
                if 模型选择工具.选择相同(当前.待定,待定):
                    return 状态
                return 模型选择状态(当前.上次使用,待定).转字典()
            if 种类!='request/header':
                return 状态
            配置=事件.数据['header']['config']
            最近使用=模型选择工具.从请求配置(配置)
            待定=None if 模型选择工具.选择相同(当前.待定,最近使用) else 当前.待定
            if 模型选择工具.选择相同(当前.上次使用,最近使用) and 待定 is 当前.待定:
                return 状态
            return 模型选择状态(最近使用,待定).转字典()
        def 视图模型选择(状态:dict)->dict:
            '线上视图：next 回退 pending 否则 lastUsed'
            当前=模型选择状态.解析(状态)
            下次=当前.待定 if 当前.待定 is not None else 当前.上次使用
            return {
                'lastUsed':当前.上次使用.转字典() if 当前.上次使用 is not None else None,
                'next':下次.转字典() if 下次 is not None else None,
            }
        上下文.sessionProjections.登记(投影定义(
            'modelSelection',2,None,初值模型选择,应用模型选择投影,视图模型选择,
        ))


class 模型选择持有:
    '可变选择持有。组装与请求两个监听器都读同一个对象'
    __slots__=('当前','组装时')

    def __init__(自身,当前:模型选择|None=None):
        '装当前选择，组装时留空等组装时填'
        自身.当前=当前
        自身.组装时=None

    def 取(自身)->模型选择|None:
        '读当前选择'
        return 自身.当前

    def 设(自身,值:模型选择|None):
        '写当前选择'
        自身.当前=值

    def __repr__(自身)->str:
        return f'模型选择持有({自身.当前!r})'

