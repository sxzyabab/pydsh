'''工具定义与作者侧模式编译。调用工具就是执行它，作者字典由定义工具编译。
'''
from dataclasses import dataclass as 数据类
from ...基础设施.通用工具 import 是否正有限数
from .json模式 import (
    断言受支持json模式,
    是否json模式记录,
    是否普通json数组,
    校验json模式值,
)
from .异常 import json模式错误,工具参数错误

__all__=(
    '工具定义','定义工具','值模式规格转json模式','参数模式规格转json模式',
    '校验参数','工具参数错误',
)

注解键表=('description','title','default','examples')

class 工具定义:
    '可调用的工具定义。说明和参数模式可以推迟到读取时求值'
    def __init__(自身,名称,说明,参数模式,输出模式,渲染,执行体,呈现元数据=None,
                 最长耗时=None,延后装载=False,投影内容=None,最终化内容=None,
                 呈现调用=None,呈现结果=None,可并行=None):
        '记下全部定义字段。说明与参数模式允许是零参可调用'
        自身.名称=名称
        自身._说明=说明
        自身._参数模式=参数模式
        自身.输出模式=输出模式
        自身.渲染=渲染
        自身.执行体=执行体
        自身.呈现元数据=呈现元数据
        自身.最长耗时=最长耗时
        自身.延后装载=延后装载
        自身.投影内容=投影内容
        自身.最终化内容=最终化内容
        自身.呈现调用=呈现调用
        自身.呈现结果=呈现结果
        自身.可并行=可并行

    @property
    def 说明(自身):
        '模型可见描述。持有可调用时当场求值'
        return 自身._说明() if callable(自身._说明) else 自身._说明

    @property
    def 参数模式(自身):
        '模型可见参数模式。持有可调用时当场求值'
        return 自身._参数模式() if callable(自身._参数模式) else 自身._参数模式

    def 换参数模式(自身,参数模式):
        '复制一份定义，只换参数模式。动态工具在根上补注解时用'
        return 工具定义(
            名称=自身.名称,
            说明=自身._说明,
            参数模式=参数模式,
            输出模式=自身.输出模式,
            渲染=自身.渲染,
            执行体=自身.执行体,
            呈现元数据=自身.呈现元数据,
            最长耗时=自身.最长耗时,
            延后装载=自身.延后装载,
            投影内容=自身.投影内容,
            最终化内容=自身.最终化内容,
            呈现调用=自身.呈现调用,
            呈现结果=自身.呈现结果,
            可并行=自身.可并行,
        )

    def __call__(自身,执行):
        '执行工具。参数不合模式时抛 工具参数错误'
        违规=校验json模式值(自身.参数模式,执行.参数,'')
        if len(违规)>0:
            raise 工具参数错误(违规)
        return 自身.执行体(执行.参数,执行)

    def 渲染结果(自身,执行,值):
        '把已校验的规范值渲染成模型可见内容块'
        return 自身.渲染(执行.参数,值)

    def 渲染元数据(自身,执行,值):
        '把已校验的规范值渲染成呈现元数据；没有投影器时给 None'
        if 自身.呈现元数据 is None:
            return None
        return 自身.呈现元数据(执行.参数,值)

    def 判断可并行(自身,参数):
        '''这次调用能否与别的调用同时跑。

        没有分类器、参数不合模式、或分类器抛错，都按独占处理
        '''
        if 自身.可并行 is None:
            return False
        if len(校验json模式值(自身.参数模式,参数,''))>0:
            return False
        try:
            return 自身.可并行(参数) is True
        except Exception:
            return False

    def 呈现待处理(自身,参数):
        '待处理卡片；作者没给或参数不合模式时给 None'
        if 自身.呈现调用 is None:
            return None
        if len(校验json模式值(自身.参数模式,参数,''))>0:
            return None
        return 自身.呈现调用(参数)

    def 呈现已完成(自身,参数,结果):
        '已完成卡片；作者没给或参数不合模式时给 None'
        if 自身.呈现结果 is None:
            return None
        if len(校验json模式值(自身.参数模式,参数,''))>0:
            return None
        return 自身.呈现结果(参数,结果)

    def __repr__(自身):
        return f'工具定义({自身.名称!r})'

def 作者错误(消息):
    '把一条作者模式违规经共享模式错误类型抛出'
    raise json模式错误([消息])

def 拷贝注解(源,目标):
    '拷贝自有注解字段，交给原始模式边界校验'
    for 键 in 注解键表:
        if 键 in 源:
            目标[键]=源[键]

def 核对作者键(源,路径,允许):
    '拒绝节点声明词表之外的作者专用键'
    for 键 in 源:
        if 键 not in 允许:
            作者错误(f'{路径}.{键} 不在值模式 DSL 支持范围内')

@数据类(frozen=True)
class 编译托盘:
    '根编译的输出格。输出格空表示还没有结果；整段替换输出格，覆盖语义与原先写 value 相同'
    输出格:list

@数据类(frozen=True)
class 编译去向:
    '已编译节点装回的位置。持有者、目标、属性键、下标按种类只用其中几项'
    种类:str
    持有者:object=None
    目标:object=None
    属性键:object=None
    下标:object=None

@数据类(frozen=True)
class 编译任务:
    '作者模式编译的一条显式栈任务'
    种类:str
    输入:object=None
    路径:object=None
    允许必填:object=None
    去向:object=None
    属性:object=None
    属性键:object=None
    属性表:object=None
    必填:object=None
    已编译:object=None

def 安装编译节点(去向,节点):
    '把已编译节点装进它该去的位置'
    match 去向.种类:
        case 'root':
            去向.持有者.输出格[:]=[节点]
        case 'property':
            去向.目标[去向.属性键]=节点
        case 'item':
            去向.目标['items']=节点
        case 'one-of':
            去向.目标[去向.下标]=节点

def 安装编译属性表(去向,已编译):
    '把已编译属性表装到根或所属对象节点上'
    if 去向.种类=='root':
        去向.持有者.输出格[:]=[已编译]
    else:
        去向.目标['properties']=已编译['properties']

def 执行模式编译(起始):
    '不递归下降地执行作者模式编译任务图'
    在途=set()#当前路径上已见节点
    任务列表=[起始]
    while len(任务列表)>0:
        任务=任务列表.pop()
        match 任务.种类:
            case 'leave':
                在途.discard(id(任务.输入))
            case 'property-map-tail':
                if len(任务.必填)>0:
                    任务.已编译['required']=任务.必填
                    if 任务.去向.种类=='object':
                        任务.去向.目标['required']=任务.必填
            case 'property':
                if not 是否json模式记录(任务.属性):
                    作者错误(任务.路径+' 必须是值模式对象')
                有必填='required' in 任务.属性
                if 有必填 and 任务.属性['required'] is not True:
                    作者错误(任务.路径+'.required 出现时必须是 true')
                if 有必填:
                    任务.必填.append(任务.属性键)
                任务列表.append(编译任务(
                    种类='value',输入=任务.属性,路径=任务.路径,允许必填=True,
                    去向=编译去向(种类='property',目标=任务.属性表,属性键=任务.属性键),
                ))
            case 'property-map':
                if not 是否json模式记录(任务.输入):
                    作者错误(任务.路径+' 必须是值模式对象表')
                输入身份=id(任务.输入)
                if 输入身份 in 在途:
                    作者错误(任务.路径+' 是循环引用')
                在途.add(输入身份)
                已编译={'properties':{}}
                必填=[]
                安装编译属性表(任务.去向,已编译)
                任务列表.append(编译任务(种类='leave',输入=任务.输入))
                任务列表.append(编译任务(
                    种类='property-map-tail',已编译=已编译,必填=必填,去向=任务.去向,
                ))
                for 键,属性 in reversed(list(任务.输入.items())):
                    任务列表.append(编译任务(
                        种类='property',属性=属性,路径=任务.路径+'.'+键,属性键=键,
                        属性表=已编译['properties'],必填=必填,
                    ))
            case 'value':
                自身_编译值(任务,任务列表,在途)

def 自身_编译值(任务,任务列表,在途):
    '编译一个作者值节点，把子任务压回任务列表'
    输入=任务.输入
    路径=任务.路径
    if not 是否json模式记录(输入):
        作者错误(路径+' 必须是值模式对象')
    输入身份=id(输入)
    if 输入身份 in 在途:
        作者错误(路径+' 是循环引用')
    在途.add(输入身份)
    允许键=list(注解键表)+(['required'] if 任务.允许必填 else [])
    节点={}
    安装编译节点(任务.去向,节点)
    任务列表.append(编译任务(种类='leave',输入=输入))
    if 'oneOf' in 输入:
        核对作者键(输入,路径,允许键+['oneOf','type'])
        if 'type' in 输入:
            作者错误(路径+' 不能同时声明 type 与 oneOf')
        if not 是否普通json数组(输入['oneOf']):
            作者错误(路径+'.oneOf 必须是至少两支的值模式数组')
        各支=[None]*len(输入['oneOf'])
        节点['oneOf']=各支
        拷贝注解(输入,节点)
        for 下标 in range(len(输入['oneOf'])-1,-1,-1):
            任务列表.append(编译任务(
                种类='value',输入=输入['oneOf'][下标],
                路径=f'{路径}.oneOf[{下标}]',允许必填=False,
                去向=编译去向(种类='one-of',目标=各支,下标=下标),
            ))
        return
    输入类型=输入.get('type')
    match 输入类型:
        case 'json':
            核对作者键(输入,路径,允许键+['type'])
            拷贝注解(输入,节点)
        case 'object':
            核对作者键(输入,路径,允许键+['type','properties','additionalProperties'])
            if not isinstance(输入.get('additionalProperties'),bool):
                作者错误(路径+'.additionalProperties 必须显式给出 true 或 false')
            节点['type']='object'
            拷贝注解(输入,节点)
            节点['additionalProperties']=输入['additionalProperties']
            if 'properties' in 输入:
                任务列表.append(编译任务(
                    种类='property-map',输入=输入['properties'],
                    路径=路径+'.properties',
                    去向=编译去向(种类='object',目标=节点),
                ))
        case 'array':
            核对作者键(输入,路径,允许键+['type','items'])
            节点['type']='array'
            拷贝注解(输入,节点)
            if 'items' in 输入:
                任务列表.append(编译任务(
                    种类='value',输入=输入['items'],路径=路径+'.items',
                    允许必填=False,去向=编译去向(种类='item',目标=节点),
                ))
        case 'string' | 'number' | 'integer' | 'boolean' | 'null':
            核对作者键(输入,路径,允许键+['type','enum','const'])
            节点['type']=输入类型
            拷贝注解(输入,节点)
            if 'enum' in 输入:
                if not 是否普通json数组(输入['enum']):
                    作者错误(路径+'.enum 必须是标量数组')
                节点['enum']=list(输入['enum'])
            if 'const' in 输入:
                节点['const']=输入['const']
        case _:
            作者错误(路径+'.type 必须是 string/number/integer/boolean/null/array/object/json，或改用 oneOf')

def 编译属性表(输入,路径):
    '编译一张隐式属性表，并收集各属性的必填性'
    托盘=编译托盘([])
    执行模式编译(编译任务(
        种类='property-map',输入=输入,路径=路径,
        去向=编译去向(种类='root',持有者=托盘),
    ))
    if len(托盘.输出格)==0:
        作者错误(路径+' 没有编译出结果')
    return 托盘.输出格[0]

def 编译值模式(输入,路径):
    '编译一个作者节点，不施加任何消费方根约束'
    托盘=编译托盘([])
    执行模式编译(编译任务(
        种类='value',输入=输入,路径=路径,允许必填=False,
        去向=编译去向(种类='root',持有者=托盘),
    ))
    if len(托盘.输出格)==0:
        作者错误(路径+' 没有编译出结果')
    return 托盘.输出格[0]

def 值模式规格转json模式(规格):
    '把一条作者侧值模式编译成受强制的原始 JSON Schema 子集'
    模式节点=编译值模式(规格,'schema')
    断言受支持json模式(模式节点)
    return 模式节点

def 参数模式规格转json模式(规格):
    '把隐式开放参数编译成原始 JSON Schema'
    已编译=编译属性表(规格,'parameters')
    模式节点={'type':'object','properties':已编译['properties']}
    if 已编译.get('required') is not None:
        模式节点['required']=已编译['required']
    断言受支持json模式(模式节点)
    return 模式节点

def 校验参数(规格,参数):
    '按隐式参数模式校验模型生成的参数'
    return 校验json模式值(参数模式规格转json模式(规格),参数,'')

def 定义工具(选项):
    '把一个作者声明的字典编译成可调用的工具定义'
    超时=选项.get('timeoutMs')
    if 超时 is not None and not 是否正有限数(超时):
        raise 作者错误(f'定义工具({选项["name"]})：timeoutMs 必须是正的有限数')
    输出=选项['output']
    return 工具定义(
        名称=选项['name'],
        说明=选项['description'],
        参数模式=参数模式规格转json模式(选项['parameters']),
        输出模式=值模式规格转json模式(输出['schema']),
        渲染=输出['render'],
        执行体=选项['execute'],
        呈现元数据=输出.get('presentationMeta'),
        最长耗时=超时,
        延后装载=选项.get('deferLoading') is True,
        投影内容=选项.get('projectContent'),
        最终化内容=选项.get('finalizeContent'),
        呈现调用=选项.get('presentCall'),
        呈现结果=选项.get('presentResult'),
        可并行=选项.get('isConcurrencySafe'),
    )
