'模型选择插件。目录服务、/model 命令与撰写器座位都在这一层'
from .异常 import 模型选择错误
from . import 代际目录
from . import 服务
from . import 提供方顺序
from . import 规格
from . import 渲染
from . import 派生
from . import 座位
from . import 目录
from . import 样式_模型选择
from .座位 import 模型选择
from .渲染 import 数据图标,所有样式
from .代际目录 import 构建模型名录

__all__=[
    '代际目录','服务','提供方顺序','模型选择','目录','异常','样式_模型选择',
    '规格','渲染','派生','座位','数据图标','所有样式',
    '行标识','会话标识','模型选择界面插件','构建模型名录',
]


def 行标识(提供方,模型):
    '不透明行键。只用来对回已经加载的分组，不解析它'
    return str(提供方)+'/'+str(模型)


def 会话标识(会话):
    '命令界面传来的会话可能是对象，也可能是字典'
    if isinstance(会话,dict):
        return 会话['sessionId']
    return 会话.sessionId


class 模型选择界面插件:
    '登记目录解析器，再挂上 /model 与撰写器座位'
    依赖=['commandUi','sessions','agents','llm','agentDefaultModel','sessionProjections','slots']

    def __init__(自身,上下文,配置值=None):
        '记下上下文与原始配置'
        自身.上下文=上下文
        自身.配置值=配置值

    def 初始化(自身):
        #命令界面就绪后登记 /model。子会话不可用，失败行只展示不能选
        上下文=自身.上下文
        上下文.启动插件(服务.模型目录解析器)

        def 弹出就绪(作用域,配置=None):
            '目录服务就绪后登记 /model'
            命令=作用域.commandUi
            模型目录服务=作用域.modelDirectories
            会话面=作用域.sessions

            def 登记():
                '把 model 命令交到命令界面'

                def 标签():
                    '命令名'
                    return '模型'

                def 说明():
                    '命令说明'
                    return '选择本会话使用的模型'

                def 可用(会话):
                    '子智能体不提供这条命令'
                    return 会话面.subagentAddress(会话标识(会话)) is None

                def 搜索标签():
                    '弹出搜索框上的中文'
                    return {
                        'placeholder':'搜索模型…',
                        'empty':'暂无可用模型',
                        'noResults':'没有匹配的模型。',
                    }

                def 选项(会话,信号=None):
                    '把目录展成弹出行。失败行看得见，但不能选'
                    if 会话面.subagentAddress(会话标识(会话)) is not None:
                        raise 模型选择错误('已指定地址的子会话不能选择模型')
                    目录快照=模型目录服务.directoryFor(会话标识(会话)).load()
                    行=[]
                    for 组 in 提供方顺序.排列模型提供方(list(目录快照.分组 or [])):
                        组名='DeepSeek 账号' if 组.get('id')=='deepseek-account' else 组.get('name')
                        当前=目录快照.当前
                        for 模型 in 组.get('models') or []:
                            项={
                                'id':行标识(组.get('id'),模型.get('id')),
                                'label':模型.get('name'),
                                'group':{'name':组.get('id'),'label':组名},
                            }
                            if (当前 is not None and 当前.get('provider')==组.get('id')
                                    and 当前.get('model')==模型.get('id')):
                                项['active']=True
                            行.append(项)
                    for 失败 in 目录快照.失败 or []:
                        失败名='DeepSeek 账号' if 失败.get('id')=='deepseek-account' else 失败.get('name')
                        行.append({
                            'id':'failure/'+str(失败.get('id')),
                            'label':失败名,
                            'detail':'目录加载失败：'+str(失败.get('message')),
                        })
                    return 行

                def 选定(选项行,会话):
                    '把点中的行对回模型并提交'
                    #同路由沿用当前力度，否则用模型的默认力度
                    if 会话面.subagentAddress(会话标识(会话)) is not None:
                        raise 模型选择错误('已指定地址的子会话不能选择模型')
                    目录对象=模型目录服务.directoryFor(会话标识(会话))
                    快照=目录对象.存储.读快照()
                    标识=选项行.get('id') if isinstance(选项行,dict) else None
                    选定值=None
                    for 组 in 快照.分组 or []:
                        for 模型 in 组.get('models') or []:
                            if 行标识(组.get('id'),模型.get('id'))!=标识:
                                continue
                            当前=快照.当前
                            同路由=(当前 is not None and 当前.get('provider')==组.get('id')
                                and 当前.get('model')==模型.get('id'))
                            if 同路由 and 当前.get('reasoningEffort') is not None:
                                力度=当前.get('reasoningEffort')
                            else:
                                推理=模型.get('reasoning')
                                力度=推理.get('defaultEffort') if isinstance(推理,dict) else None
                            选定值={'provider':组.get('id'),'model':模型.get('id')}
                            if 力度 is not None:
                                选定值['reasoningEffort']=力度
                            break
                        if 选定值 is not None:
                            break
                    if 选定值 is None:
                        raise 模型选择错误("该提供方的模型目录加载失败，请从已加载的分组里选择模型")
                    结果=目录对象.select(选定值)
                    if 结果.get('ok') is not True:
                        错=结果.get('error') or {}
                        if 错.get('code')=='session/writer-held':
                            raise 模型选择错误('当前会话已被占用，可能是其他正在运行的 DSH 导致的（如其他 dsh web、桌面端），请退出其他正在运行的 DSH 后重试。')
                        raise 模型选择错误(str(错.get('code'))+': '+str(错.get('message')))
                return 命令.register({
                    'name':'model',
                    'label':标签,
                    'description':说明,
                    'icon':数据图标,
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

        def 座位就绪(作用域,配置=None):
            '槽位声明之后挂上撰写器模型座位'
            模型目录服务=作用域.modelDirectories
            会话面=作用域.sessions

            def 登记座位():
                '登记 conversation.input.model'

                def 注入(会话标识值,*位置参数):
                    '这场会话的目录、能否使用、加载和选定'
                    目录对象=模型目录服务.directoryFor(会话标识值)
                    能用=会话面.subagentAddress(会话标识值) is None

                    def 加载():
                        '能选模型才加载。失败留在目录快照上'
                        if 能用 is not True:
                            return
                        try:
                            目录对象.load()
                        except Exception as 加载错误:
                            return

                    def 选定模型(选择):
                        '不能选模型时不提交'
                        if 能用:
                            return 目录对象.select(选择)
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
