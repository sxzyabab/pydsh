'模型设置各卡片的只读形状与份额读取'
import re
from dataclasses import dataclass,replace
from collections.abc import Callable as 可调用
from .存储 import (
    提供方行规格,提供方可用,推导密钥引用,协议选项,推理档位选项,
    读命名空间,读设置模式,读操作集,读凭据,读凭据检查,
)

__all__=[
    '提供方编辑器规格','读提供方编辑器规格',
    '编辑目标','候选项','模型分区规格','密钥已配','目标自','提供方说明',
    '快照自','读模型分区规格',
    '探询参数','目录结果','模型列表规格','容量提示','行号模式','文本自',
    '读探询参数','读模型列表规格',
]


################################ 提供方编辑器 ################################


@dataclass(frozen=True)
class 提供方编辑器规格:
    '''一张提供方卡的只读形状。
    provider 与 displayName 缺席时是空串；
    settingsPath 缺席时是空元组；
    namespace 与 schema 缺席时这张卡无法编辑；
    operations 必需；
    readOnly、hideTitle、credentialOnly、credentialRequired 与
    autoFocusCredential 缺席时为假；
    cancelLabelKey、submitLabelKey 与 submitBusyLabelKey 缺席时用默认文案；
    onClose 必需，收到是否写过设置；
    onBusyChange 缺席时不通知外层；
    onSubmitCredential 缺席时提交前不做额外动作；
    credential 与 credentialChecks 缺席时没有凭据信息；
    defaultBaseURL、baseURLEnv、nativeAuth 与 declared 缺席时没有。'''
    提供方:object=None
    显示名:object=None
    设置路径:tuple=()
    命名空间:object=None
    模式:object=None
    操作:object=None
    只读:bool=False
    隐藏标题:bool=False
    仅凭据:bool=False
    凭据必填:bool=False
    自动聚焦凭据:bool=False
    取消标签:object=None
    提交标签:object=None
    提交中标签:object=None
    关闭:可调用=None
    忙变:object=None
    提交凭据前:object=None
    凭据:object=None
    凭据检查:object=None
    默认基址:object=None
    基址环境:tuple=()
    原生认证:object=None
    声明:bool=False


def 读提供方编辑器规格(属性):
    '外部份额只在这里读一次，缺席语义见 提供方编辑器规格'
    if type(属性) is not dict:
        raise TypeError('提供方编辑器份额必须是 dict')
    if 属性.get('onClose') is None:
        raise ValueError('提供方编辑器份额缺少 onClose')
    操作=读操作集(属性.get('operations'))
    if 操作 is None:
        raise ValueError('提供方编辑器份额缺少 operations')
    #路径和基址环境缺席时按空元组。布尔开关只有 True 才算打开
    路径=属性.get('settingsPath')
    if type(路径) not in (list,tuple):
        路径=()
    基址环境=属性.get('baseURLEnv')
    if type(基址环境) not in (list,tuple):
        基址环境=()
    return 提供方编辑器规格(
        提供方=属性.get('provider'),
        显示名=属性.get('displayName'),
        设置路径=tuple(路径),
        命名空间=读命名空间(属性.get('namespace')),
        模式=读设置模式(属性.get('schema')),
        操作=操作,
        只读=属性.get('readOnly') is True,
        隐藏标题=属性.get('hideTitle') is True,
        仅凭据=属性.get('credentialOnly') is True,
        凭据必填=属性.get('credentialRequired') is True,
        自动聚焦凭据=属性.get('autoFocusCredential') is True,
        取消标签=属性.get('cancelLabelKey'),
        提交标签=属性.get('submitLabelKey'),
        提交中标签=属性.get('submitBusyLabelKey'),
        关闭=属性['onClose'],
        忙变=属性.get('onBusyChange'),
        提交凭据前=属性.get('onSubmitCredential'),
        凭据=读凭据(属性.get('credential')),
        凭据检查=读凭据检查(属性.get('credentialChecks')),
        默认基址=属性.get('defaultBaseURL'),
        基址环境=tuple(基址环境),
        原生认证=属性.get('nativeAuth'),
        声明=属性.get('declared') is True,
    )


################################ 模型分区 ################################


@dataclass(frozen=True)
class 编辑目标:
    '一张编辑卡要的提供方身份。托管引用只在已配置且可写时带上'
    提供方:str=''
    显示名:str=''
    设置命名空间:str=''
    设置路径:tuple=()
    凭据引用:object=None
    声明:bool=False
    默认基址:object=None
    基址环境:object=None
    原生认证:object=None


@dataclass(frozen=True)
class 候选项:
    '一个还没配置的目录提供方与它的命名空间'
    提供方行:提供方行规格=提供方行规格()
    命名空间:object=None


@dataclass(frozen=True)
class 模型分区规格:
    '''模型分区这一轮的只读形状。
    状态缺席时按 idle，错误缺席时为 None，可写缺席时为假；
    行列表缺席时为空，命名空间表缺席时为空；
    模式与操作缺席时为空，由编辑器自己报缺；
    协议与推理档位缺席时为空；
    目录提供与自定义提供为假时不画添加入口。'''
    状态:str='idle'
    错误:object=None
    可写:bool=False
    行列表:tuple=()
    命名空间表:dict=None
    模式:object=None
    操作:object=None
    协议:tuple=()
    推理档位:tuple=()
    已配置:tuple=()
    可添加:tuple=()
    目录提供:bool=False
    自定义提供:bool=False
    任一可用:bool=False


def 密钥已配(行):
    '档案点了引用就看那条凭据，否则看页面推导出来的引用'
    if 行.密钥引用 != None:
        return 行.凭据 is not None and 行.凭据.已配置 is True
    return 行.派生凭据 is not None and 行.派生凭据.已配置 is True


def 目标自(行):
    '编辑器要的身份。托管引用只在约定引用已配置且可写时带上'
    目标=编辑目标(
        提供方=行.条目.提供方,
        显示名=行.条目.显示名,
        设置命名空间=行.条目.设置命名空间,
        设置路径=行.条目.设置路径,
        声明=行.条目.声明,
        默认基址=行.条目.默认基址,
        基址环境=行.条目.基址环境,
        原生认证=行.条目.原生认证,
    )
    托管=推导密钥引用(行.条目.提供方)
    if 行.密钥引用==托管:
        if 行.凭据 is not None:
            if 行.凭据.已配置 is True and 行.凭据.可写 is True:
                目标=replace(目标,凭据引用=托管)
    return 目标


def 提供方说明(模板,目标):
    '把 {provider} 换成显示名；和路由相同就只写路由'
    if 目标.提供方==目标.显示名:
        标签=目标.提供方
    else:
        标签=目标.显示名+' ('+目标.提供方+')'
    return 模板.replace('{provider}',标签)


def 快照自(属性):
    '从 控制器 读出整份页面快照。没有控制器时没有快照'
    if '控制器' not in 属性:
        return None
    return 属性['控制器'].存储.读快照()


def 读模型分区规格(属性,快照):
    '外部快照只在这里读一次，缺席语义见 模型分区规格'
    if 快照 is None:
        return 模型分区规格()
    状态=快照.状态
    错误=快照.错误
    可写=快照.可写
    行列表=快照.行列表
    空间=快照.命名空间
    已配置=[]
    任一可用=False
    可添加=[]
    目录提供=False
    #没配上、命名空间还在的放进可添加。协议和推理档从 llm-pi-ai 读
    for 行 in 行列表:
        if 行.已配置 is True:
            已配置.append(行)
        if 提供方可用(行) is True:
            任一可用=True
        if 行.条目.设置命名空间 in 空间:
            目录提供=True
            命名空间=空间[行.条目.设置命名空间]
            if 行.已配置 is not True:
                可添加.append(候选项(提供方行=行,命名空间=命名空间))
    派=None
    if 'llm-pi-ai' in 空间:
        派=空间['llm-pi-ai']
    协议=()
    推理=()
    模式=属性['schema'] if 'schema' in 属性 else None
    操作=读操作集(
        属性['operations'] if 'operations' in 属性 else None)
    if 派 != None:
        协议=协议选项(派,模式)
        推理=推理档位选项(派,模式)
    return 模型分区规格(
        状态=状态,
        错误=错误,
        可写=可写,
        行列表=行列表,
        命名空间表=空间,
        模式=模式,
        操作=操作,
        协议=协议,
        推理档位=推理,
        已配置=tuple(已配置),
        可添加=tuple(可添加),
        目录提供=目录提供,
        自定义提供=派 != None,
        任一可用=任一可用,
    )


################################ 模型列表 ################################

容量提示={'contextWindow':'256K','maxTokens':'32K'}
行号模式=re.compile(r'^\d+')


def 文本自(模型,键):
    '行上的文本字段。不是字符串就当空'
    值=模型[键] if 键 in 模型 else None
    if type(值) is str:
        return 值
    return ''


@dataclass(frozen=True)
class 探询参数:
    '一次端点探询要带的东西。缺席字段不进请求'
    设置命名空间:object=None
    提供方:object=None
    基址:object=None
    协议:object=None
    密钥:object=None

    def 可问(自身):
        '有提供方或有基址就能问'
        if 自身.提供方 != None:
            return True
        if type(自身.基址) is str and len(自身.基址)>0:
            return True
        return False


@dataclass(frozen=True)
class 目录结果:
    '一次目录探询的结果。models 是原始模型字典的元组'
    提供方:str=''
    模型:tuple=()


@dataclass(frozen=True)
class 模型列表规格:
    '''模型列表的只读形状。
    models 缺席或不是列表时为空；
    overridden 缺席时是 None，为真显示已自定义，为假显示继承；
    disabled 缺席时不禁用；
    onReset 缺席时没有恢复默认；
    onChange 必需，收到新的模型元组；
    catalogProvider 缺席时不向目录探询；
    reasoningLevels 缺席时没有推理档位；
    defaultInput 缺席时没有继承输入类型；
    probe 缺席时不能问端点；
    probeBlocked 缺席时没有阻挡说明；
    operations 必需，至少要有 探询模型；
    onBusyChange 缺席时不通知外层；
    页面能力由渲染器给，候选对话框靠它落地。'''
    模型列表:tuple=()
    已覆盖:object=None
    禁用:bool=False
    重置:object=None
    变更:可调用=None
    目录提供方:object=None
    推理档位:tuple=()
    默认输入:object=None
    探询:探询参数=探询参数()
    探询阻挡:object=None
    操作:object=None
    忙变:object=None
    页面能力:object=None


def 读探询参数(属性):
    '读出端点探询参数。缺席字段按 None'
    值=属性['probe'] if 'probe' in 属性 else None
    if type(值) is not dict:
        return 探询参数()
    return 探询参数(
        设置命名空间=值['settingsNs'] if 'settingsNs' in 值 else None,
        提供方=值['provider'] if 'provider' in 值 else None,
        基址=值['baseURL'] if 'baseURL' in 值 else None,
        协议=值['api'] if 'api' in 值 else None,
        密钥=值['apiKey'] if 'apiKey' in 值 else None,
    )


def 读模型列表规格(属性):
    '外部份额只在这里读一次，缺席语义见 模型列表规格'
    if type(属性) is not dict:
        raise TypeError('模型列表编辑器份额必须是 dict')
    if 'onChange' not in 属性 or 属性['onChange'] == None:
        raise ValueError('模型列表编辑器份额缺少 onChange')
    #模型表和推理档缺席时按空。默认输入只有列表才留下
    模型表=属性['models'] if 'models' in 属性 else ()
    if type(模型表) is not list and type(模型表) is not tuple:
        模型表=()
    已覆盖=None
    if 'overridden' in 属性:
        已覆盖=属性['overridden']
    推理档位=属性['reasoningLevels'] if 'reasoningLevels' in 属性 else ()
    if type(推理档位) is not list and type(推理档位) is not tuple:
        推理档位=()
    默认输入=None
    if 'defaultInput' in 属性:
        回退=属性['defaultInput']
        if type(回退) is list or type(回退) is tuple:
            默认输入=tuple(回退)
    操作=读操作集(属性.get('operations'))
    if 操作 is None:
        raise ValueError('模型列表编辑器份额缺少 operations')
    页面能力=属性.get('页面能力')
    return 模型列表规格(
        模型列表=tuple(模型表),
        已覆盖=已覆盖,
        禁用=属性.get('disabled') is True,
        重置=属性.get('onReset'),
        变更=属性['onChange'],
        目录提供方=属性.get('catalogProvider'),
        推理档位=tuple(推理档位),
        默认输入=默认输入,
        探询=读探询参数(属性),
        探询阻挡=属性.get('probeBlocked'),
        操作=操作,
        忙变=属性.get('onBusyChange'),
        页面能力=页面能力,
    )
