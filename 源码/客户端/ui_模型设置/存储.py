'模型设置页的拼合存储，以及份额归一用的只读数据类'
import re
from dataclasses import dataclass,replace,field as 字段
from collections.abc import Callable as 可调用
from ..ui_模型选择 import 构建模型名录

__all__=[
    '模型设置变了','推导密钥引用','协议选项','推理档位选项','提供方可用','模型设置存储',
    '模型设置状态','模型设置快照',
    '凭据状态','命名空间视图','设置模式','操作集','提供方条目','提供方行规格',
    '读凭据','读凭据检查','读命名空间','读设置模式','读操作集',
    '读提供方条目','读提供方行',
]

模型设置变了='model-settings/changed'#模型设置快照每次写入后广播

探测路由='\u0000probe'
密钥清洗=re.compile(r'[^A-Z0-9]+')


def 取键(字典,键,缺省=None):
    '读一个键。键不在时返回缺省，缺省语义由调用方在 docstring 里写清'
    if 键 in 字典:
        return 字典[键]
    return 缺省


def 推导密钥引用(提供方):
    '路由标识大写后，非字母数字换成下划线，再加 _API_KEY'
    return 密钥清洗.sub('_',提供方.upper())+'_API_KEY'


@dataclass(frozen=True)
class 凭据状态:
    '一条凭据的只读状态。来源是保存位置，缺席表示不知道'
    已配置:bool=False
    可写:bool=False
    来源:object=None


@dataclass(frozen=True)
class 命名空间视图:
    '一个设置命名空间的只读视图。缺席字段按 None 交给调用方判断'
    名字:str=''
    修订:object=None
    模式:object=None
    用户:object=None
    基础:object=None
    设置值:object=None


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


@dataclass(frozen=True)
class 操作集:
    '模型页交给宿主的四个动作。全都必需'
    存凭据:可调用=None
    卸凭据:可调用=None
    写设置:可调用=None
    探询模型:可调用=None


@dataclass(frozen=True)
class 提供方条目:
    '提供方目录里的一行事实。显示名已按账号路由改写，原文留给槽位业主'
    提供方:str=''
    显示名:str=''
    设置命名空间:str=''
    设置路径:tuple=()
    活跃:bool=False
    声明:bool=False
    默认基址:object=None
    基址环境:object=None
    原生认证:object=None
    错误:object=None
    原文:object=None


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


def 读凭据(值):
    '把一条凭据视图收成只读状态。缺席或不是对象时表示没有凭据'
    if 值 == None:
        return None
    if type(值) is 凭据状态:
        return 值
    if type(值) is not dict:
        return None
    已配置=值.get('configured') is True
    可写=值.get('writable') is True
    return 凭据状态(已配置=已配置,可写=可写,来源=取键(值,'source'))


def 读凭据检查(值):
    '把按引用排的凭据表收成只读状态。缺席时没有这张表'
    if 值 == None or type(值) is not dict:
        return None
    结果={}
    for 引用,条目 in 值.items():
        状态=读凭据(条目)
        if 状态 is not None:
            结果[引用]=状态
    return 结果


def 读命名空间(值):
    '把一个设置命名空间视图收成只读数据。缺席或类型不对时没有视图'
    if 值 == None:
        return None
    if type(值) is 命名空间视图:
        return 值
    if type(值) is not dict:
        return None
    return 命名空间视图(
        名字=取键(值,'ns',''),
        修订=取键(值,'revision'),
        模式=取键(值,'schema'),
        用户=取键(值,'user'),
        基础=取键(值,'base'),
        设置值=取键(值,'value'),
    )


def 读设置模式(值):
    '读出设置 schema 的七个入口。缺任何一个都返回 None，由调用方报错'
    if 值 == None:
        return None
    if type(值) is 设置模式:
        return 值
    if type(值) is not dict:
        return None
    名字=('再水合','校验','路径节点','取路径','有路径','设路径','删路径')
    for 名字项 in 名字:
        if 名字项 not in 值 or callable(值[名字项]) is not True:
            return None
    return 设置模式(
        再水合=值['再水合'],校验=值['校验'],路径节点=值['路径节点'],
        取路径=值['取路径'],有路径=值['有路径'],设路径=值['设路径'],
        删路径=值['删路径'],
    )


def 读操作集(值):
    '读出模型页交给宿主的四个动作。缺任何一个都返回 None，由调用方报错'
    if 值 == None:
        return None
    if type(值) is 操作集:
        return 值
    if type(值) is not dict:
        return None
    for 名字项 in ('存凭据','卸凭据','写设置','探询模型'):
        if 名字项 not in 值 or callable(值[名字项]) is not True:
            return None
    return 操作集(
        存凭据=值['存凭据'],卸凭据=值['卸凭据'],
        写设置=值['写设置'],探询模型=值['探询模型'],
    )


def 读提供方条目(条目):
    '把一个目录条目收成只读事实。设置路径缺席时是空元组'
    if type(条目) is not dict:
        raise TypeError('提供方条目必须是 dict')
    路径=取键(条目,'settingsPath')
    if type(路径) is not list and type(路径) is not tuple:
        路径=()
    提供方=条目['provider']
    显示名=取键(条目,'displayName',提供方)
    if 提供方=='deepseek-account':
        显示名='DeepSeek 账号'
    return 提供方条目(
        提供方=提供方,
        显示名=显示名,
        设置命名空间=取键(条目,'settingsNs',''),
        设置路径=tuple(路径),
        活跃=取键(条目,'active') is True,
        声明=取键(条目,'declared') is True,
        默认基址=取键(条目,'defaultBaseURL'),
        基址环境=取键(条目,'baseURLEnv'),
        原生认证=取键(条目,'nativeAuth'),
        错误=取键(条目,'error'),
        原文=条目,
    )


def 读提供方行(行):
    '把存储拼出的一行收成只读规格。凭据字段在另一次读取时补上'
    if type(行) is not dict:
        raise TypeError('提供方行必须是 dict')
    return 提供方行规格(
        条目=读提供方条目(行['entry']),
        已配置=取键(行,'configured') is True,
        可移除=取键(行,'removable') is True,
        密钥引用=取键(行,'apiKeyEnv'),
        凭据=读凭据(取键(行,'credential')),
        派生凭据=读凭据(取键(行,'derivedCredential')),
        凭据检查=读凭据检查(取键(行,'credentialChecks')),
        账号可用=取键(行,'accountAvailable'),
    )


def 提供方可用(行):
    '路由已登记，且档案点名的凭据已经存上。没点名引用的走提供方自己的认证'
    if 行.条目.活跃 is not True:
        return False
    if 行.条目.提供方=='deepseek-account':
        return 行.账号可用 is True
    if 行.密钥引用 == None:
        return True
    return 行.凭据 is not None and 行.凭据.已配置 is True


def 协议选项(命名空间,模式):
    '从命名空间自己的 schema 读出可声明的协议标识'
    if 命名空间 == None:
        return ()
    再水合=None
    路径节点=None
    if type(模式) is 设置模式:
        再水合=模式.再水合
        路径节点=模式.路径节点
    elif type(模式) is dict:
        再水合=取键(模式,'再水合')
        路径节点=取键(模式,'路径节点')
    if 再水合 is None or 路径节点 is None:
        return ()
    根=再水合(命名空间.模式)
    节点=路径节点(根,['providers',探测路由,'api'])
    if type(节点) is not dict or 取键(节点,'type')!='union':
        return ()
    列表=取键(节点,'list')
    if type(列表) is not list:
        return ()
    结果=[]
    for 项 in 列表:
        if type(项) is not dict:
            continue
        值=取键(项,'value')
        if type(值) is str:
            结果.append(值)
    return tuple(结果)


def 推理档位选项(命名空间,模式):
    '从同一份 schema 读出 reasoningEfforts 接受的档位，按升级顺序'
    # 取出再水合和路径节点，缺了就没有档位
    if 命名空间 == None:
        return ()
    再水合=None
    路径节点=None
    if type(模式) is 设置模式:
        再水合=模式.再水合
        路径节点=模式.路径节点
    elif type(模式) is dict:
        再水合=取键(模式,'再水合')
        路径节点=取键(模式,'路径节点')
    if 再水合 is None or 路径节点 is None:
        return ()
    # 沿 reasoningEfforts 的键模式收集档位
    路径=['providers',探测路由,'models','0','reasoningEfforts']
    节点=路径节点(再水合(命名空间.模式),路径)
    分支=[]
    if type(节点) is dict and type(取键(节点,'list')) is list:
        分支=节点['list']
    键模式=None
    for 支 in 分支:
        if type(支) is dict and 取键(支,'type')=='dict':
            键模式=取键(支,'sKey')
            break
    列表=[]
    if type(键模式) is dict and type(取键(键模式,'list')) is list:
        列表=键模式['list']
    结果=[]
    for 项 in 列表:
        if type(项) is not dict:
            continue
        值=取键(项,'value')
        if type(值) is str:
            结果.append(值)
    return tuple(结果)


@dataclass
class 模型设置状态:
    '模型设置页的一份宿主快照'
    状态:str='idle'
    错误:object=None
    凭据错误:object=None
    可写:bool=False
    行列表:tuple=()
    命名空间:dict=字段(default_factory=dict)


class 模型设置快照:
    '模型设置页快照的唯一所有者。每次写入后广播一次'

    def __init__(自身,上下文):
        '状态就长在存储上'
        自身.上下文=上下文
        自身.状态=模型设置状态()

    def 读快照(自身):
        '当前快照。两次变化之间是同一个对象'
        return 自身.状态

    def 订模型设置(自身,监听):
        '模型页快照换一份就通知。广播不带载荷，监听直收'
        return 自身.上下文.监听(模型设置变了,监听)

    def 改(自身,函数):
        '在原快照上改，再广播'
        函数(自身.状态)
        自身.上下文.广播(模型设置变了)


class 模型设置存储:
    '拼合可配置提供方目录、设置命名空间和所引用的凭据'
    def __init__(自身,上下文,模式):
        '空闲快照。描述缓存归 configForms 服务'
        自身.上下文=上下文
        自身.模式=模式
        自身.存储=模型设置快照(上下文)
        自身.世代=0

    def 加载(自身):
        '重读整页。后一次调用盖过还没发布的前一次'
        自身.世代=自身.世代+1
        自身.读取(自身.世代)

    def 读取(自身,世代):
        '目录和设置描述读完后，再按引用批量描述凭据'
        # 先标加载，列不出提供方就整页失败
        def 标加载(状态):
            '进入加载并清掉整页错误'
            状态.状态='loading'
            状态.错误=None
        自身.存储.改(标加载)
        try:
            已注册=自身.上下文.llm.列出提供方()
            已声明=自身.上下文.llm.列出可配置提供方()
        except Exception as 错误:
            自身.失败(str(错误))
            return
        # 读设置描述；这一代已被盖过就停
        try:
            设置=自身.上下文.获取服务('settings',False)
            if 设置 is None:
                视图={'writable':False,'namespaces':[]}#设置没上线：模型目录照常显示，配置一律只读
            else:
                视图={'writable':设置.writable,'namespaces':设置.describe({'redactSecrets':True})}
        except Exception as 错误:
            自身.失败(str(错误))
            return
        if 世代!=自身.世代:
            return
        # 声明过的用目录条目，只注册的补一行
        活跃=set()
        for 提供方 in 已注册:
            活跃.add(提供方['id'])
        已有声明=set()
        for 条目 in 已声明:
            已有声明.add(条目['provider'])
        目录=[]
        for 条目 in 已声明:
            目录.append(读提供方条目(条目))
        for 提供方 in 已注册:
            if 提供方['id'] in 已有声明:
                continue
            目录.append(提供方条目(
                提供方=提供方['id'],
                显示名=提供方['name'],
                设置命名空间='',
                设置路径=(),
                活跃=True,
                原文={
                    'provider':提供方['id'],
                    'displayName':提供方['name'],
                    'settingsNs':'',
                    'settingsPath':[],
                    'active':True,
                },
            ))
        def 排序键(条目):
            '账号、官方 DeepSeek，然后保持原顺序'
            if 条目.提供方=='deepseek-account':
                return 0
            if 条目.提供方=='deepseek-official':
                return 1
            return 2
        目录.sort(key=排序键)
        可写=取键(视图,'writable') is True
        空间={}
        for 视图项 in 取键(视图,'namespaces',()):
            命名空间=读命名空间(视图项)
            if 命名空间 is not None:
                空间[命名空间.名字]=命名空间
        # 按命名空间算已配置、可移除和点名的密钥
        行表=[]
        for 条目 in 目录:
            命名空间=None
            if 条目.设置命名空间 in 空间:
                命名空间=空间[条目.设置命名空间]
            已配置=False
            if 命名空间 is not None:
                已配置=len(条目.设置路径)==0
                if 已配置 is not True:
                    已配置=自身.模式.取路径(
                        命名空间.设置值,条目.设置路径) is not None
            可移除=False
            if 命名空间 is not None and len(条目.设置路径)>0:
                可移除=自身.模式.有路径(
                    命名空间.用户,条目.设置路径)
                可移除=可移除 and not 自身.模式.有路径(
                    命名空间.基础,条目.设置路径)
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
        # 账号路由看名录里有没有模型
        有账号=False
        for 行 in 行表:
            if 行.条目.提供方=='deepseek-account':
                有账号=True
                break
        if 有账号:
            名录=构建模型名录(自身.上下文)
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
        # 收集要问的密钥引用
        引用集=[]
        见过=set()
        for 行 in 行表:
            if 行.条目.提供方=='deepseek-account':
                continue
            名单=[]
            if 行.密钥引用 is None:
                名单.append(推导密钥引用(行.条目.提供方))
                原生=行.条目.原生认证
                if type(原生) is dict and type(取键(原生,'env')) is list:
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
                描述=自身.上下文.credentialsController.describe(
                    引用集[起点:起点+64])
            except Exception as 错误:
                凭证错误=str(错误)
                break
            if type(描述) is dict:
                凭证.update(描述)
            起点=起点+64
        # 把凭据贴回行上再发布
        if 世代!=自身.世代:
            return
        发布=[]
        for 行 in 行表:
            if 行.条目.提供方=='deepseek-account':
                if 行.账号可用 is True:
                    发布.append(行)
                continue
            点名=None
            if 行.密钥引用 is not None and 行.密钥引用 in 凭证:
                点名=读凭据(凭证[行.密钥引用])
            派生=None
            if 行.密钥引用 is None:
                引用=推导密钥引用(行.条目.提供方)
                if 引用 in 凭证:
                    派生=读凭据(凭证[引用])
            检查=None
            if 凭证错误 is None:
                检查={}
                检查引用=[]
                if 行.密钥引用 is None:
                    原生=行.条目.原生认证
                    if type(原生) is dict and type(取键(原生,'env')) is list:
                        检查引用=原生['env']
                else:
                    检查引用=[行.密钥引用]
                for 引用 in 检查引用:
                    if 引用 in 凭证:
                        检查[引用]=读凭据(凭证[引用])
            发布.append(replace(
                行,凭据=点名,派生凭据=派生,凭据检查=检查))
        def 标就绪(状态):
            '发布拼好的行和命名空间'
            状态.状态='ready'
            状态.错误=None
            状态.凭据错误=凭证错误
            状态.可写=可写
            状态.行列表=tuple(发布)
            状态.命名空间=空间
        自身.存储.改(标就绪)

    def 失败(自身,消息):
        '整页读取失败。已有行留着，错误说明换上这次的'
        def 标失败(状态):
            '记下失败说明'
            状态.状态='error'
            状态.错误=消息
        自身.存储.改(标失败)
