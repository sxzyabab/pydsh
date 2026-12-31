'模型设置页的拼合存储，以及份额归一用的只读数据类'
from __future__ import annotations
lazy import re
lazy from dataclasses import dataclass,replace
lazy from collections.abc import Callable as 可调用
lazy from typing import TYPE_CHECKING as 仅类型检查
lazy from ...工具.值 import 解析数据类,字段,任意json
lazy from ..ui_模型选择 import 代际目录
if 仅类型检查:
    from ...依赖.cordis import 上下文

__all__=[
    '模型设置变了','密钥引用工具','设置模式选项','模型设置存储',
    '模型设置状态','模型设置阶段','空闲阶段','加载中阶段','就绪阶段','失败阶段',
    '凭据状态','凭据检查表','命名空间视图','命名空间表','设置模式','操作集',
    '提供方条目','提供方行规格',
    '写设置结果','已写入','写入冲突','写入被拒','探询结果','探询找到','探询被拒',
]

模型设置变了='model-settings/changed'#模型设置快照每次发布后广播

探测路由='\u0000probe'#从 schema 里读协议与档位时借用的路由标识
密钥清洗=re.compile(r'[^A-Z0-9]+')


class 密钥引用工具:
    '提供方路由到凭据引用的换算'

    @staticmethod
    def 推导(提供方:str)->str:
        '路由标识大写后，非字母数字换成下划线，再加 _API_KEY'
        return 密钥清洗.sub('_',提供方.upper())+'_API_KEY'


################################ 凭据 ################################

@解析数据类(错误=ValueError)
class 凭据状态:
    '一条凭据的只读状态。来源是保存位置，缺席表示不知道'
    已配置:bool=字段(键名='configured',默认值=False)
    可写:bool=字段(键名='writable',默认值=False)
    来源:任意json|None=字段(键名='source',默认值=None)

    @classmethod
    def 从原始(类,值:object)->凭据状态|None:
        '把凭据服务的视图收成只读状态。缺席或不是对象时没有凭据'
        if 值 == None:
            return None
        if type(值) is 类:
            return 值
        if type(值) is not dict:
            return None
        归一={'configured':值.get('configured') is True,
            'writable':值.get('writable') is True}
        if 'source' in 值:
            归一['source']=值['source']
        return 类.解析(归一)


@解析数据类(错误=ValueError)
class 凭据检查表:
    '按凭据引用排的一张只读检查表。表里没有的引用表示没查过'
    条目:tuple=字段(默认值=())

    @classmethod
    def 从原始(类,值:object)->凭据检查表|None:
        '把凭据服务按引用返回的表收成只读表。缺席或类型不对时没有这张表'
        if 值 == None:
            return None
        if type(值) is 类:
            return 值
        if type(值) is not dict:
            return None
        条目=[]
        for 引用,视图 in 值.items():
            状态=凭据状态.从原始(视图)
            if 状态 is not None:
                条目.append((引用,状态))
        return 类.解析({'条目':list(条目)})

    def 取(自身,引用:str)->凭据状态|None:
        '这条引用的状态。没查过时是 None'
        for 键,状态 in 自身.条目:
            if 键==引用:
                return 状态
        return None


################################ 设置命名空间 ################################

@解析数据类(错误=ValueError)
class 命名空间视图:
    '一个设置命名空间的只读视图。缺席字段按 None 交给调用方判断'
    名字:str=字段(键名='ns',默认值='')
    修订:任意json|None=字段(键名='revision',默认值=None)
    模式:任意json|None=字段(键名='schema',默认值=None)
    用户:任意json|None=字段(键名='user',默认值=None)
    基础:任意json|None=字段(键名='base',默认值=None)
    设置值:任意json|None=字段(键名='value',默认值=None)

    @classmethod
    def 从原始(类,值:object)->命名空间视图|None:
        '把一个设置命名空间视图收成只读数据。缺席或类型不对时没有视图'
        if 值 == None:
            return None
        if type(值) is 类:
            return 值
        if type(值).__name__=='命名空间描述':
            return 类(
                名字=值.命名空间,
                修订=值.修订,
                模式=值.模式,
                用户=值.用户,
                基础=值.基线,
                设置值=值.当前值,
            )
        if type(值) is not dict:
            return None
        归一={}
        for 键 in ('ns','revision','schema','user','base','value'):
            if 键 in 值:
                归一[键]=值[键]
        return 类.解析(归一)


@解析数据类(错误=ValueError)
class 命名空间表:
    '按名字排的一张设置命名空间视图表'
    条目:tuple=字段(默认值=())

    @classmethod
    def 从原始(类,值:object)->命名空间表:
        '把设置服务返回的命名空间表收成只读表。非对象的项跳过'
        条目=[]
        if type(值) is list or type(值) is tuple:
            for 项 in 值:
                命名空间=命名空间视图.从原始(项)
                if 命名空间 is not None:
                    条目.append((命名空间.名字,命名空间))
        return 类.解析({'条目':list(条目)})

    def 有(自身,名字:str)->bool:
        '这个名字的命名空间读到了'
        for 键,视图 in 自身.条目:
            if 键==名字:
                return True
        return False

    def 取(自身,名字:str)->命名空间视图|None:
        '这个名字的命名空间。读不到时是 None'
        for 键,视图 in 自身.条目:
            if 键==名字:
                return 视图
        return None


@dataclass(frozen=True)
class 设置模式:
    '设置 schema 的七个入口。全都必需，缺一个就说明份额错了'
    再水合:可调用=None
    校验:可调用=None
    路径节点:可调用=None
    取路径:可调用=None
    有路径:可调用=None
    设路径:可调用=None
    删路径:可调用=None

    @classmethod
    def 从原始(类,值:object)->设置模式|None:
        '读出七个入口。缺任何一个都返回 None，由调用方报错'
        if 值 == None:
            return None
        if type(值) is 类:
            return 值
        if type(值) is not dict:
            return None
        for 名字 in ('再水合','校验','路径节点','取路径','有路径','设路径','删路径'):
            if (名字 not in 值) or callable(值[名字]) is not True:
                return None
        return 类(
            再水合=值['再水合'],校验=值['校验'],路径节点=值['路径节点'],
            取路径=值['取路径'],有路径=值['有路径'],设路径=值['设路径'],
            删路径=值['删路径'],
        )


@dataclass(frozen=True)
class 操作集:
    '模型页交给宿主的四个动作。全都必需'
    存凭据:可调用=None
    卸凭据:可调用=None
    写设置:可调用=None
    探询模型:可调用=None

    @classmethod
    def 从原始(类,值:object)->操作集|None:
        '读出四个动作。缺任何一个都返回 None，由调用方报错'
        if 值 == None:
            return None
        if type(值) is 类:
            return 值
        if type(值) is not dict:
            return None
        for 名字 in ('存凭据','卸凭据','写设置','探询模型'):
            if (名字 not in 值) or callable(值[名字]) is not True:
                return None
        return 类(
            存凭据=值['存凭据'],卸凭据=值['卸凭据'],
            写设置=值['写设置'],探询模型=值['探询模型'],
        )


################################ 宿主动作的结局 ################################

class 写设置结果:
    '一次设置写入的结局。界面按类型分支'

@dataclass(frozen=True)
class 已写入(写设置结果):
    '宿主收下了。视图是写入后那一节的描述'
    视图:object=None

@dataclass(frozen=True)
class 写入冲突(写设置结果):
    '卡片打开期间这一节被别处改过'
    消息:str=''

@dataclass(frozen=True)
class 写入被拒(写设置结果):
    '宿主拒绝，或设置服务还没上线'
    消息:str=''


class 探询结果:
    '一次端点探询的结局。界面按类型分支'

@dataclass(frozen=True)
class 探询找到(探询结果):
    '端点列出的模型。原始模型字典原样带着'
    模型:tuple=()

@dataclass(frozen=True)
class 探询被拒(探询结果):
    '探询没走通'
    消息:str=''


################################ 提供方 ################################

@解析数据类(错误=TypeError)
class 提供方条目:
    '提供方目录里的一行事实。显示名已按账号路由改写，原文留给槽位业主'
    提供方:str=字段(键名='provider',默认值='')
    显示名:str=字段(键名='displayName',默认值='')
    设置命名空间:str=字段(键名='settingsNs',默认值='')
    设置路径:tuple[任意json,...]=字段(键名='settingsPath',默认值=())
    活跃:bool=字段(键名='active',默认值=False)
    声明:bool=字段(键名='declared',默认值=False)
    默认基址:任意json|None=字段(键名='defaultBaseURL',默认值=None)
    基址环境:任意json|None=字段(键名='baseURLEnv',默认值=None)
    原生认证:任意json|None=字段(键名='nativeAuth',默认值=None)
    错误:任意json|None=字段(键名='error',默认值=None)
    原文:任意json|None=字段(默认值=None)

    @classmethod
    def 从原始(类,条目:object)->提供方条目:
        '把一个目录条目收成只读事实。设置路径缺席时是空元组'
        if type(条目) is not dict:
            raise TypeError('提供方条目必须是 dict')
        路径=条目['settingsPath'] if 'settingsPath' in 条目 else None
        if type(路径) is not list and type(路径) is not tuple:
            路径=()
        提供方=条目['provider']
        显示名=提供方
        if 'displayName' in 条目:
            显示名=条目['displayName']
        if 提供方=='deepseek-account':
            显示名='DeepSeek 账号'
        归一={
            'provider':提供方,
            'displayName':显示名,
            'settingsNs':条目['settingsNs'] if 'settingsNs' in 条目 else '',
            'settingsPath':list(路径),
            'active':('active' in 条目) and (条目['active'] is True),
            'declared':('declared' in 条目) and (条目['declared'] is True),
            'defaultBaseURL':条目['defaultBaseURL']
                if 'defaultBaseURL' in 条目 else None,
            'baseURLEnv':条目['baseURLEnv'] if 'baseURLEnv' in 条目 else None,
            'nativeAuth':条目['nativeAuth'] if 'nativeAuth' in 条目 else None,
            'error':条目['error'] if 'error' in 条目 else None,
            '原文':条目,
        }
        return 类.解析(归一)


@dataclass(frozen=True)
class 提供方行规格:
    '拼合后的一行。凭据、派生凭据与检查表都已是只读状态'
    条目:提供方条目=提供方条目()
    已配置:bool=False
    可移除:bool=False
    密钥引用:object=None
    凭据:object=None
    派生凭据:object=None
    凭据检查:object=None
    账号可用:object=None

    def 密钥已配(自身)->bool:
        '档案点了引用就看那条凭据，否则看页面推导出来的引用'
        if 自身.密钥引用 != None:
            return 自身.凭据 is not None and 自身.凭据.已配置 is True
        return 自身.派生凭据 is not None and 自身.派生凭据.已配置 is True

    def 可用(自身)->bool:
        '路由已登记，且档案点名的凭据已经存上。没点名引用的走提供方自己的认证'
        if 自身.条目.活跃 is not True:
            return False
        if 自身.条目.提供方=='deepseek-account':
            return 自身.账号可用 is True
        if 自身.密钥引用 == None:
            return True
        return 自身.凭据 is not None and 自身.凭据.已配置 is True


################################ 快照 ################################

class 模型设置阶段:
    '模型设置页快照所处的阶段。读法用 isinstance 分支'


@dataclass(frozen=True)
class 空闲阶段(模型设置阶段):
    '还没读过一次'


@dataclass(frozen=True)
class 加载中阶段(模型设置阶段):
    '正在读目录、设置与凭据'


@dataclass(frozen=True)
class 就绪阶段(模型设置阶段):
    '目录、设置与凭据都读到了'


@dataclass(frozen=True)
class 失败阶段(模型设置阶段):
    '整页读取失败，错误说明换成这次的'
    错误:str=''


@dataclass(frozen=True)
class 模型设置状态:
    '模型设置页的一份快照。行与命名空间跨阶段保留，页面重读时不闪空'
    阶段:模型设置阶段=空闲阶段()
    行列表:tuple=()
    命名空间表:命名空间表=命名空间表()
    可写:bool=False
    凭据错误:object=None


class 模型设置快照:
    '模型设置页快照的唯一所有者。每次发布后广播一次'

    def __init__(自身,上下文:上下文):
        '空闲快照。描述缓存归 configForms 服务'
        自身.上下文=上下文
        自身.状态=模型设置状态()

    def 读快照(自身)->模型设置状态:
        '当前快照。两次发布之间是同一个对象'
        return 自身.状态

    def 发布(自身,状态:模型设置状态):
        '换一份快照再广播'
        自身.状态=状态
        自身.上下文.广播(模型设置变了)


################################ 拼合存储 ################################

class 模型设置存储:
    '拼合可配置提供方目录、设置命名空间和所引用的凭据'

    def __init__(自身,上下文:上下文,模式:设置模式):
        '空闲快照。描述缓存归 configForms 服务'
        自身.上下文=上下文
        自身.模式=模式
        自身.存储=模型设置快照(上下文)
        自身.世代=0
        自身.上份=模型设置状态()#失败与加载中都沿用上一份的行与命名空间

    def 加载(自身):
        '重读整页。后一次调用盖过还没发布的前一次'
        自身.世代=自身.世代+1
        自身.读取(自身.世代)

    def 读取(自身,世代:int):
        '目录和设置描述读完后，再按引用批量描述凭据'
        上份=自身.上份
        自身.存储.发布(模型设置状态(
            阶段=加载中阶段(),行列表=上份.行列表,
            命名空间表=上份.命名空间表,可写=上份.可写,凭据错误=上份.凭据错误))
        #先列提供方。列不出就整页失败
        try:
            已注册=自身.上下文.llm.列出提供方()
            已声明=自身.上下文.llm.列出可配置提供方()
        except Exception as 错误:
            自身.失败(str(错误))
            return
        #再读设置描述。这一代已被盖过就停
        try:
            设置=自身.上下文.获取服务('settings',False)
            if 设置 is None:
                视图={'writable':False,'namespaces':[]}#设置没上线：目录照常显示，配置一律只读
            else:
                视图={'writable':设置.可写,'namespaces':设置.描述命名空间(True)}
        except Exception as 错误:
            自身.失败(str(错误))
            return
        if 世代!=自身.世代:
            return
        #声明过的用目录条目，只注册的补一行
        已有声明=set()
        for 条目 in 已声明:
            已有声明.add(条目['provider'])
        目录=[]
        for 条目 in 已声明:
            目录.append(提供方条目.从原始(条目))
        for 提供方 in 已注册:
            if 提供方['id'] in 已有声明:
                continue
            目录.append(提供方条目(
                提供方=提供方['id'],
                显示名=提供方['name'],
                活跃=True,
                原文={
                    'provider':提供方['id'],
                    'displayName':提供方['name'],
                    'settingsNs':'',
                    'settingsPath':[],
                    'active':True,
                },
            ))

        def 排序键(条目:提供方条目)->int:
            '账号、官方 DeepSeek，然后保持原顺序'
            if 条目.提供方=='deepseek-account':
                return 0
            if 条目.提供方=='deepseek-official':
                return 1
            return 2

        目录.sort(key=排序键)
        可写=视图['writable'] is True
        空间=命名空间表.从原始(视图['namespaces'] if 'namespaces' in 视图 else ())
        #按命名空间算已配置、可移除和点名的密钥
        行表=[]
        for 条目 in 目录:
            命名空间=空间.取(条目.设置命名空间)
            已配置=False
            if 命名空间 is not None:
                已配置=len(条目.设置路径)==0
                if 已配置 is not True:
                    已配置=自身.模式.取路径(命名空间.设置值,条目.设置路径) is not None
            可移除=False
            if 命名空间 is not None and len(条目.设置路径)>0:
                可移除=自身.模式.有路径(命名空间.用户,条目.设置路径)
                可移除=可移除 and not 自身.模式.有路径(命名空间.基础,条目.设置路径)
            引用=None
            if 条目.提供方!='deepseek-account' and 命名空间 is not None:
                档案=自身.模式.取路径(命名空间.设置值,条目.设置路径)
                if type(档案) is dict and 'apiKeyEnv' in 档案:
                    名=档案['apiKeyEnv']
                    if type(名) is str and len(名)>0:
                        引用=名
            行表.append(提供方行规格(
                条目=条目,已配置=已配置,可移除=可移除,密钥引用=引用,
            ))
        #账号路由看名录里有没有模型
        有账号=False
        for 行 in 行表:
            if 行.条目.提供方=='deepseek-account':
                有账号=True
                break
        if 有账号:
            名录=代际目录.构建模型名录(自身.上下文)
            账号可用=False
            for 组 in 名录['groups']:
                if 组['id']=='deepseek-account' and len(组['models'])>0:
                    账号可用=True
                    break
            新表=[]
            for 行 in 行表:
                if 行.条目.提供方=='deepseek-account':
                    行=replace(行,账号可用=账号可用)
                新表.append(行)
            行表=新表
        #收集要问的密钥引用
        引用集=[]
        见过=set()
        for 行 in 行表:
            if 行.条目.提供方=='deepseek-account':
                continue
            名单=[]
            if 行.密钥引用 is None:
                名单.append(密钥引用工具.推导(行.条目.提供方))
                原生=行.条目.原生认证
                if type(原生) is dict and 'env' in 原生:
                    if type(原生['env']) is list:
                        名单.extend(原生['env'])
            else:
                名单.append(行.密钥引用)
            for 引用 in 名单:
                if 引用 not in 见过:
                    见过.add(引用)
                    引用集.append(引用)
        凭证={}
        凭证错误=None
        起点=0
        while 起点<len(引用集):
            try:
                描述=自身.上下文.credentialsController.描述凭据(
                    引用集[起点:起点+64])
            except Exception as 错误:
                凭证错误=str(错误)
                break
            if type(描述) is dict:
                凭证.update(描述)
            起点=起点+64
        if 世代!=自身.世代:
            return
        #把凭据贴回行上再发布
        发布=[]
        for 行 in 行表:
            if 行.条目.提供方=='deepseek-account':
                if 行.账号可用 is True:
                    发布.append(行)
                continue
            点名=None
            if 行.密钥引用 is not None and 行.密钥引用 in 凭证:
                点名=凭据状态.从原始(凭证[行.密钥引用])
            派生=None
            if 行.密钥引用 is None:
                引用=密钥引用工具.推导(行.条目.提供方)
                if 引用 in 凭证:
                    派生=凭据状态.从原始(凭证[引用])
            检查=None
            if 凭证错误 is None:
                检查引用=[]
                if 行.密钥引用 is None:
                    原生=行.条目.原生认证
                    if type(原生) is dict and 'env' in 原生:
                        if type(原生['env']) is list:
                            检查引用=原生['env']
                else:
                    检查引用=[行.密钥引用]
                检查条目=[]
                for 引用 in 检查引用:
                    if 引用 in 凭证:
                        状态=凭据状态.从原始(凭证[引用])
                        if 状态 is not None:
                            检查条目.append((引用,状态))
                检查=凭据检查表(条目=tuple(检查条目))
            发布.append(replace(行,凭据=点名,派生凭据=派生,凭据检查=检查))
        就绪=模型设置状态(
            阶段=就绪阶段(),行列表=tuple(发布),命名空间表=空间,
            可写=可写,凭据错误=凭证错误)
        自身.上份=就绪
        自身.存储.发布(就绪)

    def 失败(自身,消息:str):
        '整页读取失败。已有行留着，错误说明换上这次的'
        上份=自身.上份
        自身.存储.发布(模型设置状态(
            阶段=失败阶段(错误=消息),行列表=上份.行列表,
            命名空间表=上份.命名空间表,可写=上份.可写,凭据错误=上份.凭据错误))


################################ 从 schema 读选项 ################################

class 设置模式选项:
    '命名空间 schema 里可声明的协议标识与推理档位。schema 节点是外部 JSON，只在读取处按键取'

    @staticmethod
    def 协议(命名空间:命名空间视图|None,模式:设置模式|None)->tuple:
        '从命名空间自己的 schema 读出可声明的协议标识'
        if 命名空间 == None or 模式 is None:
            return ()
        根=模式.再水合(命名空间.模式)
        节点=模式.路径节点(根,['providers',探测路由,'api'])
        if type(节点) is not dict:
            return ()
        分支=节点.get('oneOf') or 节点.get('anyOf')
        if not isinstance(分支,list):
            return ()
        return 设置模式选项.取值列(tuple(分支))

    @staticmethod
    def 推理档位(命名空间:命名空间视图|None,模式:设置模式|None)->tuple:
        '从同一份 schema 读出 reasoningEfforts 接受的档位，按升级顺序'
        if 命名空间 == None or 模式 is None:
            return ()
        路径=['providers',探测路由,'models','0','reasoningEfforts']
        节点=模式.路径节点(模式.再水合(命名空间.模式),路径)
        if type(节点) is not dict:
            return ()
        分支=节点.get('oneOf') or 节点.get('anyOf')
        if isinstance(分支,list):
            for 支 in 分支:
                if type(支) is not dict:
                    continue
                附加=支.get('additionalProperties')
                if isinstance(附加,dict):
                    return 设置模式选项.取值列(设置模式选项.枚举于(附加))
        return 设置模式选项.取值列(设置模式选项.枚举于(节点))

    @staticmethod
    def 枚举于(节点:object)->tuple:
        '节点自己的 enum 分支。没有枚举时是空元组'
        if type(节点) is not dict:
            return ()
        允许=节点.get('enum')
        if isinstance(允许,list):
            return tuple(允许)
        return ()

    @staticmethod
    def 取值列(列表:tuple)->tuple:
        '联合分支里每一项的 const 或 enum 单值。只收字符串'
        结果=[]
        for 项 in 列表:
            if type(项) is not dict:
                continue
            值=项.get('const')
            if type(值) is str:
                结果.append(值)
                continue
            允许=项.get('enum')
            if isinstance(允许,list) and len(允许)==1 and type(允许[0]) is str:
                结果.append(允许[0])
        return tuple(结果)
