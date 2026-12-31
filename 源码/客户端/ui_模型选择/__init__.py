'模型选择插件。目录服务、/model 命令与撰写器座位都在这一层'
from __future__ import annotations
lazy from typing import TYPE_CHECKING as 仅类型检查
lazy from . import (
    代际目录,
    异常,
    提供方顺序,
    服务,
    规格,
    派生,
    渲染,
    样式_模型选择,
    目录,
    座位,
)
lazy from .异常 import 模型选择错误
lazy from .代际目录 import 代际目录
lazy from .渲染 import 渲染工具,所有样式
lazy from .座位 import 模型选择
lazy from .规格 import 选定失败,选定成功,选择规格
if 仅类型检查:
    from ...依赖.cordis import 上下文

__all__=[
    '模型选择错误',
    '代际目录',
    '模型选择界面插件',
]


class 模型选择标识工具:
    '命令界面行键与会话标识的换算'

    @staticmethod
    def 行标识(提供方:object,模型:object)->str:
        '不透明行键。只用来对回已经加载的分组，不解析它'
        return str(提供方)+'/'+str(模型)

    @staticmethod
    def 会话标识(会话:object)->object:
        '命令界面传来的会话可能是对象，也可能是字典'
        if isinstance(会话,dict):
            return 会话['sessionId']
        return 会话.sessionId

class 模型选择界面插件:
    '登记目录解析器，再挂上 /model 与撰写器座位'
    依赖=['commandUi','sessions','agents','llm','agentDefaultModel','sessionProjections','slots']

    def __init__(自身,上下文:上下文,配置值:object=None):
        '记下上下文与原始配置'
        自身.上下文=上下文
        自身.配置值=配置值

    def 初始化(自身):
        '启动目录解析器，再挂上 /model 命令与撰写器模型座位'
        #命令界面就绪后登记 /model。子会话不可用，失败行只展示不能选
        上下文=自身.上下文
        上下文.启动插件(服务.模型目录解析器)

        def 弹出就绪(作用域:上下文,配置:object=None):
            '目录服务就绪后登记 /model'
            命令=作用域.commandUi
            模型目录服务=作用域.modelDirectories
            会话面=作用域.sessions

            def 登记()->object:
                '把 model 命令交到命令界面'

                def 标签()->str:
                    '命令名'
                    return '模型'

                def 说明()->str:
                    '命令说明'
                    return '选择本会话使用的模型'

                def 可用(会话:object)->bool:
                    '子智能体不提供这条命令'
                    return 会话面.subagentAddress(模型选择标识工具.会话标识(会话)) is None

                def 搜索标签()->dict:
                    '弹出搜索框上的中文'
                    return {
                        'placeholder':'搜索模型…',
                        'empty':'暂无可用模型',
                        'noResults':'没有匹配的模型。',
                    }

                def 选项(会话:object,信号:object=None)->list:
                    '把目录展成弹出行。失败行看得见，但不能选'
                    if 会话面.subagentAddress(模型选择标识工具.会话标识(会话)) is not None:
                        模型选择错误.抛出子会话不可选()
                    快照=模型目录服务.获取会话目录(模型选择标识工具.会话标识(会话)).加载()
                    行列表=[]
                    当前=快照.当前
                    for 分组 in 快照.分组:
                        组名=分组.显示名()
                        for 模型 in 分组.模型列:
                            行项={
                                'id':模型选择标识工具.行标识(分组.标识,模型.标识),
                                'label':模型.名称,
                                'group':{'name':分组.标识,'label':组名},
                            }
                            if 当前 is not None and 当前.同路由(分组.标识,模型.标识):
                                行项['active']=True
                            行列表.append(行项)
                    for 失败 in 快照.失败:
                        行列表.append({
                            'id':'failure/'+str(失败.标识),
                            'label':失败.显示名(),
                            'detail':'目录加载失败：'+失败.消息,
                        })
                    return 行列表

                def 选定(选项行:object,会话:object):
                    '把点中的行对回模型并提交'
                    #同路由沿用当前力度，否则用模型的默认力度
                    if 会话面.subagentAddress(模型选择标识工具.会话标识(会话)) is not None:
                        模型选择错误.抛出子会话不可选()
                    目录对象=模型目录服务.获取会话目录(模型选择标识工具.会话标识(会话))
                    快照=目录对象.存储.读快照()
                    if type(选项行) is dict and 'id' in 选项行:
                        标识=选项行['id']
                    else:
                        标识=None
                    选定值=None
                    当前=快照.当前
                    for 分组 in 快照.分组:
                        for 模型 in 分组.模型列:
                            if 模型选择标识工具.行标识(分组.标识,模型.标识)!=标识:
                                continue
                            同路由=(当前 is not None
                                and 当前.同路由(分组.标识,模型.标识))
                            if 同路由 and 当前.力度 is not None:
                                力度=当前.力度
                            else:
                                力度=None if 模型.推理 is None else 模型.推理.默认力度
                            选定值=选择规格(
                                提供方=分组.标识,
                                模型=模型.标识,
                                力度=力度,
                            )
                            break
                        if 选定值 is not None:
                            break
                    if 选定值 is None:
                        raise 模型选择错误(
                            '该提供方的模型目录加载失败，请从已加载的分组里选择模型')
                    结果=目录对象.提交选择(选定值)
                    if isinstance(结果,选定失败):
                        raise 模型选择错误(结果.命令失败文本())
                    if not isinstance(结果,选定成功):
                        raise TypeError('未知的模型选择结果：'+type(结果).__name__)
                return 命令.register({
                    'name':'model',
                    'label':标签,
                    'description':说明,
                    'icon':渲染工具.数据图标,
                    'available':可用,
                    'ui':{
                        'kind':'popupSelect',
                        'searchMode':'fuzzy-label',
                        'searchLabels':搜索标签,
                        'options':选项,
                        'onSelect':选定,
                    },
                })
            作用域.副作用(登记,'ui-model-selection: /model contribution')
        上下文.依赖启动(['commandUi','modelDirectories'],弹出就绪)

        def 座位就绪(作用域:上下文,配置:object=None):
            '槽位声明之后挂上撰写器模型座位'
            模型目录服务=作用域.modelDirectories
            会话面=作用域.sessions

            def 登记座位()->object:
                '登记 conversation.input.model'

                def 注入(会话标识值:object,*位置参数:object)->dict:
                    '这场会话的目录、能否使用、加载和选定'
                    目录对象=模型目录服务.获取会话目录(会话标识值)
                    能用=会话面.subagentAddress(会话标识值) is None

                    def 加载():
                        '能选模型才加载。失败留在目录快照上'
                        if 能用 is not True:
                            return
                        try:
                            目录对象.加载()
                        except Exception:
                            #失败已由目录账本写进快照，这里只止住回调异常
                            return

                    def 选定模型(选择:选择规格)->选定成功|选定失败|None:
                        '不能选模型时不提交'
                        if 能用:
                            return 目录对象.提交选择(选择)
                        return None
                    return {
                        'available':能用,
                        '目录':目录对象,
                        'load':加载,
                        'select':选定模型,
                    }
                return 作用域.slots.register({
                    'name':'conversation.input.model',
                    'inject':注入,
                },模型选择)
            #挂到撰写器的模型槽。注入按这场会话现取目录
            作用域.slots.inject('conversation.input.model',登记座位)
        上下文.依赖启动(['slots','modelDirectories'],座位就绪)


default=模型选择界面插件
