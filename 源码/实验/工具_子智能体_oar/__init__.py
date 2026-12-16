'一个委派工具为每个任务选择已配置的外部提供方'
from ...依赖.schemastery import 字典字段,字符串字段
from ...内核.工具 import 定义工具
from ...子智能体.子智能体 import 子智能体错误
from ...子智能体.子智能体工具 import 作为工具失败

__all__=['工具_子智能体_oar插件','配置']

def 归一配置(数据):
    '补上工具名默认值。providers 必须是非空别名表'
    if not isinstance(数据,dict):
        raise TypeError('subagent_oar 配置必须是对象')
    内层=字典字段(字典结构={
        'providers':字典字段(键值结构=(字符串字段(),字符串字段(最小长度=1))),
        'toolName':字符串字段(最小长度=1,默认值='subagent_oar'),
    })
    内层.校验数据(数据)
    if 'providers' not in 数据 or not isinstance(数据['providers'],dict):
        raise TypeError('subagent_oar：providers 必须至少包含一个非空的运行时别名')
    提供方表=dict(数据['providers'])
    if len(提供方表)==0 or any((not isinstance(别名,str)) or len(别名.strip())==0 for 别名 in 提供方表):
        raise TypeError('subagent_oar：providers 必须至少包含一个非空的运行时别名')
    for 运行时别名 in 提供方表.values():
        if not isinstance(运行时别名,str) or len(运行时别名)==0:
            raise TypeError('subagent_oar：providers 必须至少包含一个非空的运行时别名')
    工具名=数据['toolName'] if 'toolName' in 数据 and 数据['toolName'] is not None else 'subagent_oar'
    if not isinstance(工具名,str) or len(工具名)==0:
        raise TypeError('subagent_oar：toolName 必须是非空字符串')
    return {'providers':提供方表,'toolName':工具名}

class 配置模式:
    '部署方持有的运行时别名与面向模型的工具名'
    def 校验数据(自身,数据=None):
        '加载前归一化。缺省工具名是 subagent_oar'
        if 数据 is None:
            数据={}
        return 归一配置(数据)

配置=配置模式()

def 读取字段(对象,字段名):
    '执行上下文和激活回执都可能是字典'
    if isinstance(对象,dict):
        return 对象[字段名] if 字段名 in 对象 else None
    return getattr(对象,字段名,None)

def 提供方可续或继承(提供方):
    '一次性且上下文独立才允许。中文提供方用中文属性'
    if 提供方 is None:
        return False
    准备=getattr(提供方,'准备可续运行',None)
    if 准备 is None:
        准备=getattr(提供方,'prepareContinuable',None)
    if 准备 is not None:
        return True
    if hasattr(提供方,'继承父上下文'):
        return bool(提供方.继承父上下文)
    return bool(getattr(提供方,'inheritsParentContext',False))

class 工具_子智能体_oar插件:
    '注册一个工具，每次调用选择一个已配置的外部提供方'
    依赖=['tools','subagents']
    Config=配置

    def __init__(自身,上下文,配置值=None):
        '记下上下文与原始配置'
        自身.上下文=上下文
        自身.配置值=配置值

    def 初始化(自身):
        '启动时按配置的外部提供方登记委派工具'
        上下文=自身.上下文
        配置值=自身.配置值
        部署配置=配置值 if isinstance(配置值,dict) and 'toolName' in 配置值 else 归一配置(配置值 or {})
        提供方表=dict(部署配置['providers'])
        if len(提供方表)==0 or any(len(别名.strip())==0 for 别名 in 提供方表):
            raise ValueError('subagent_oar：providers 必须至少包含一个非空的运行时别名')
        工具名=部署配置['toolName']
        def 执行(参数,执行):
            '启动一次父投递的激活，返回子标识。失败直接抛出'
            父=执行.智能体
            if 父 is None:
                raise ValueError('subagent_oar requires a calling agent')
            提供方名=提供方表[参数['runtime']]
            提供方=上下文.subagents.取提供方(提供方名)
            if 提供方可续或继承(提供方):
                raise ValueError('subagent_oar 需要一个拥有独立对话上下文的一次性提供方')
            请求={'parent':父,'prompt':[{'type':'text','text':参数['prompt']}]}
            if 'cwd' in 参数 and 参数['cwd'] is not None:
                请求['cwd']=参数['cwd']
            try:
                激活=上下文.subagents.启动激活({
                    'provider':提供方名,
                    'label':参数['description'],
                    'request':请求,
                    'signal':None,#执行对象不带信号
                    'delivery':'parent',
                })
            except 子智能体错误 as 错误:
                作为工具失败(错误)
            return {'kind':'activation','subagentId':读取字段(激活,'childId')}
        def 呈现调用(参数):
            '待处理卡片用任务描述'
            return {'card':'generic','title':参数['description'],'rawInput':参数}
        def 渲染启动(_参数,结果值):
            '面向模型的启动回执'
            return [{'type':'text','text':'已启动子智能体 '+str(结果值['subagentId'])}]
        def 并发安全():
            '各次委派互不占用同一子上下文'
            return True

        #登记一次性外部委派工具及其参数
        上下文.tools.登记(定义工具({
            'name':工具名,
            'description':'把一个自洽的任务委派给已配置的外部智能体。每次调用选择它的运行时。'
                +'子智能体在自己的上下文里工作，看不到这次对话。'
                +'这个工具返回子 id；稍后的完成通知里有它的最终回答。'
                +'子智能体不接受后续消息。一起启动相互独立的任务，并在它们运行时继续做有用的工作。'
                +'当只剩下等待它们的结果时，结束这一轮，不要轮询。',
            'parameters':{
                'runtime':{
                    'type':'string',
                    'required':True,
                    'enum':list(提供方表.keys()),
                    'description':'这次任务使用的已配置外部运行时。',
                },
                'description':{
                    'type':'string',
                    'required':True,
                    'description':'委派任务的简短说明，用于显示。',
                },
                'prompt':{
                    'type':'string',
                    'required':True,
                    'description':'完整、自洽的任务。包含外部智能体需要的全部上下文。',
                },
                'cwd':{
                    'type':'string',
                    'description':'子智能体的初始工作目录。相对路径使用你的当前目录；省略则继承它。',
                },
            },
            'output':{
                'schema':{
                    'type':'object',
                    'additionalProperties':False,
                    'properties':{
                        'kind':{'type':'string','required':True,'const':'activation'},
                        'subagentId':{'type':'string','required':True},
                    },
                },
                'render':渲染启动,
            },
            'isConcurrencySafe':并发安全,
            'execute':执行,
            'presentCall':呈现调用,
        }))

default=工具_子智能体_oar插件
