'''工具定义与作者侧模式编译。调用工具就是执行它，作者字典由 定义工具 编译。

作者模式编译用显式任务栈而不是递归下降；栈任务与装回位置都是不可变值，
编译进度（输出格、在途节点、任务表）归编译器自己持有。
'''
from __future__ import annotations
from collections.abc import Callable as 可调用
from dataclasses import dataclass as 数据类
from typing import TYPE_CHECKING as 仅类型检查
from ...基础设施.通用工具 import 是否正有限数,重载运算符
from .json模式 import 模式校验工具
from .异常 import json模式错误,工具参数错误
if 仅类型检查:
    from .执行 import 工具执行

__all__=(
    '工具定义','工具定义工具','工具参数错误',
)

注解键表=('description','title','default','examples')


class 工具定义:
    '可调用的工具定义。说明和参数模式可以推迟到读取时求值'
    def __init__(自身,名称:str,说明:str|可调用,参数模式:dict|可调用,输出模式:dict,渲染:可调用,执行体:可调用,呈现元数据:可调用|None=None,
                 最长耗时:object=None,延后装载:bool=False,投影内容:可调用|None=None,最终化内容:可调用|None=None,
                 呈现调用:可调用|None=None,呈现结果:可调用|None=None,可并行:可调用|None=None):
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
    def 说明(自身)->str:
        '模型可见描述。持有可调用时当场求值'
        return 自身._说明() if callable(自身._说明) else 自身._说明

    @property
    def 参数模式(自身)->dict:
        '模型可见参数模式。持有可调用时当场求值'
        return 自身._参数模式() if callable(自身._参数模式) else 自身._参数模式

    def 换参数模式(自身,参数模式:object)->工具定义:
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

    @重载运算符('()')
    def 调用(自身,执行:工具执行)->object:
        '执行工具。参数不合模式时抛 工具参数错误'
        违规=模式校验工具.校验值(自身.参数模式,执行.参数,'')
        if len(违规)>0:
            raise 工具参数错误(违规)
        return 自身.执行体(执行.参数,执行)

    def 渲染结果(自身,执行:工具执行,值:object)->list:
        '把已校验的规范值渲染成模型可见内容块'
        return 自身.渲染(执行.参数,值)

    def 渲染元数据(自身,执行:工具执行,值:object)->object|None:
        '把已校验的规范值渲染成呈现元数据；没有投影器时给 None'
        if 自身.呈现元数据 is None:
            return None
        return 自身.呈现元数据(执行.参数,值)

    def 判断可并行(自身,参数:object)->bool:
        '''这次调用能否与别的调用同时跑。

        没有分类器、参数不合模式、或分类器抛错，都按独占处理
        '''
        if 自身.可并行 is None:
            return False
        if len(模式校验工具.校验值(自身.参数模式,参数,''))>0:
            return False
        try:
            return 自身.可并行(参数) is True
        except Exception:
            return False

    def 呈现待处理(自身,参数:object)->object|None:
        '待处理卡片；作者没给或参数不合模式时给 None'
        if 自身.呈现调用 is None:
            return None
        if len(模式校验工具.校验值(自身.参数模式,参数,''))>0:
            return None
        return 自身.呈现调用(参数)

    def 呈现已完成(自身,参数:object,结果:object)->object|None:
        '已完成卡片；作者没给或参数不合模式时给 None'
        if 自身.呈现结果 is None:
            return None
        if len(模式校验工具.校验值(自身.参数模式,参数,''))>0:
            return None
        return 自身.呈现结果(参数,结果)

    def __repr__(自身)->str:
        return f'工具定义({自身.名称!r})'


@数据类(frozen=True)
class 编译去向:
    '已编译节点装回的位置。持有者、目标、属性键、下标按种类只用其中几项'
    种类:str
    持有者:object=None
    目标:object=None
    属性键:object=None
    下标:object=None


class 编译任务:
    '作者模式编译的一条显式栈任务。必填表是这一层正在累积的可变工作态'
    def __init__(自身,种类:str,输入:object=None,路径:str='',允许必填:bool=False,去向:object=None,
                 属性:object=None,属性键:object=None,属性表:object=None,必填:object=None,已编译:object=None):
        '记下一条待办；用到的字段按种类而定'
        自身.种类=种类
        自身.输入=输入
        自身.路径=路径
        自身.允许必填=允许必填
        自身.去向=去向
        自身.属性=属性
        自身.属性键=属性键
        自身.属性表=属性表
        自身.必填=必填
        自身.已编译=已编译


class 作者模式编译器:
    '把一个作者侧值模式编译成受强制的原始 JSON Schema 子集'
    def __init__(自身):
        '建空输出格、空在途表与空任务表'
        自身.输出格=[]
        自身.在途=set()#当前路径上已见节点
        自身.任务表=[]

    @staticmethod
    def 抛作者错误(消息:str):
        '把一条作者模式违规经共享模式错误类型抛出'
        raise json模式错误([消息])

    def 编译属性表(自身,输入:object,路径:str)->dict:
        '编译一张隐式属性表，并收集各属性的必填性'
        自身.输出格=[]
        自身.任务表=[编译任务('property-map',输入,路径,
            去向=编译去向('root',持有者=自身))]
        自身.执行()
        if len(自身.输出格)==0:
            自身.抛作者错误(路径+' 没有编译出结果')
        return 自身.输出格[0]

    def 编译值模式(自身,输入:object,路径:str)->dict:
        '编译一个作者节点，不施加任何消费方根约束'
        自身.输出格=[]
        自身.任务表=[编译任务('value',输入,路径,去向=编译去向('root',持有者=自身))]
        自身.执行()
        if len(自身.输出格)==0:
            自身.抛作者错误(路径+' 没有编译出结果')
        return 自身.输出格[0]

    def 执行(自身):
        '不递归下降地执行作者模式编译任务图'
        while len(自身.任务表)>0:
            任务=自身.任务表.pop()
            match 任务.种类:
                case 'leave':
                    自身.在途.discard(id(任务.输入))
                case 'property-map-tail':
                    自身._收属性表尾(任务)
                case 'property':
                    自身._压属性(任务)
                case 'property-map':
                    自身._压属性表(任务)
                case _:
                    自身._编译值(任务)

    def _收属性表尾(自身,任务:编译任务):
        '属性走完后把必填表补进已编译属性表与对象节点'
        if len(任务.必填)==0:
            return
        任务.已编译['required']=任务.必填
        if 任务.去向.种类=='object':
            任务.去向.目标['required']=任务.必填

    def _压属性(自身,任务:编译任务):
        '校验一条属性的必填声明，并把它压成值编译任务'
        if not 模式校验工具.是否json模式记录(任务.属性):
            自身.抛作者错误(任务.路径+' 必须是值模式对象')
        有必填='required' in 任务.属性
        if 有必填 and 任务.属性['required'] is not True:
            自身.抛作者错误(任务.路径+'.required 出现时必须是 true')
        if 有必填:
            任务.必填.append(任务.属性键)
        自身.任务表.append(编译任务(
            'value',任务.属性,任务.路径,允许必填=True,
            去向=编译去向('property',目标=任务.属性表,属性键=任务.属性键),
        ))

    def _压属性表(自身,任务:编译任务):
        '校验属性表、查环，再倒序压入各属性任务'
        if not 模式校验工具.是否json模式记录(任务.输入):
            自身.抛作者错误(任务.路径+' 必须是值模式对象表')
        输入身份=id(任务.输入)
        if 输入身份 in 自身.在途:
            自身.抛作者错误(任务.路径+' 是循环引用')
        自身.在途.add(输入身份)
        已编译={'properties':{}}
        必填=[]
        自身._装属性表(任务.去向,已编译)
        自身.任务表.append(编译任务('leave',任务.输入))
        自身.任务表.append(编译任务(
            'property-map-tail',已编译=已编译,必填=必填,去向=任务.去向,
        ))
        for 键,属性 in reversed(list(任务.输入.items())):
            自身.任务表.append(编译任务(
                'property',属性=属性,路径=任务.路径+'.'+键,属性键=键,
                属性表=已编译['properties'],必填=必填,
            ))

    def _编译值(自身,任务:编译任务):
        '编译一个作者值节点，把子任务压回任务列表'
        输入=任务.输入
        路径=任务.路径
        if not 模式校验工具.是否json模式记录(输入):
            自身.抛作者错误(路径+' 必须是值模式对象')
        输入身份=id(输入)
        if 输入身份 in 自身.在途:
            自身.抛作者错误(路径+' 是循环引用')
        自身.在途.add(输入身份)
        允许键=list(注解键表)+(['required'] if 任务.允许必填 else [])
        节点={}
        自身._装节点(任务.去向,节点)
        自身.任务表.append(编译任务('leave',输入))
        if 'oneOf' in 输入:
            自身._编译联合(输入,路径,允许键,节点)
            return
        输入类型=输入.get('type')
        match 输入类型:
            case 'json':
                自身._核对作者键(输入,路径,允许键+['type'])
                自身._拷贝注解(输入,节点)
            case 'object':
                自身._编译对象(输入,路径,允许键,节点)
            case 'array':
                自身._编译数组(输入,路径,允许键,节点)
            case 'string' | 'number' | 'integer' | 'boolean' | 'null':
                自身._编译标量(输入,路径,允许键,节点,输入类型)
            case _:
                自身.抛作者错误(
                    路径+'.type 必须是 string/number/integer/boolean/null/array/object/json，或改用 oneOf'
                )

    def _编译联合(自身,输入:dict,路径:str,允许键:list,节点:dict):
        '联合不能与 type 并存，且至少两支'
        自身._核对作者键(输入,路径,允许键+['oneOf','type'])
        if 'type' in 输入:
            自身.抛作者错误(路径+' 不能同时声明 type 与 oneOf')
        if not 模式校验工具.是否普通json数组(输入['oneOf']):
            自身.抛作者错误(路径+'.oneOf 必须是至少两支的值模式数组')
        各支=[None]*len(输入['oneOf'])
        节点['oneOf']=各支
        自身._拷贝注解(输入,节点)
        for 下标 in range(len(输入['oneOf'])-1,-1,-1):
            自身.任务表.append(编译任务(
                'value',输入['oneOf'][下标],
                路径=f'{路径}.oneOf[{下标}]',允许必填=False,
                去向=编译去向('one-of',目标=各支,下标=下标),
            ))

    def _编译对象(自身,输入:dict,路径:str,允许键:list,节点:dict):
        '对象必须显式声明 additionalProperties，属性表交给下一层任务'
        自身._核对作者键(输入,路径,允许键+['type','properties','additionalProperties'])
        if not isinstance(输入.get('additionalProperties'),bool):
            自身.抛作者错误(路径+'.additionalProperties 必须显式给出 true 或 false')
        节点['type']='object'
        自身._拷贝注解(输入,节点)
        节点['additionalProperties']=输入['additionalProperties']
        if 'properties' not in 输入:
            return
        自身.任务表.append(编译任务(
            'property-map',输入['properties'],
            路径=路径+'.properties',
            去向=编译去向('object',目标=节点),
        ))

    def _编译数组(自身,输入:dict,路径:str,允许键:list,节点:dict):
        '数组的 items 是可选的一个值模式'
        自身._核对作者键(输入,路径,允许键+['type','items'])
        节点['type']='array'
        自身._拷贝注解(输入,节点)
        if 'items' not in 输入:
            return
        自身.任务表.append(编译任务(
            'value',输入['items'],路径+'.items',允许必填=False,
            去向=编译去向('item',目标=节点),
        ))

    def _编译标量(自身,输入:dict,路径:str,允许键:list,节点:dict,输入类型:str):
        '标量只带 enum 与 const 两种约束'
        自身._核对作者键(输入,路径,允许键+['type','enum','const'])
        节点['type']=输入类型
        自身._拷贝注解(输入,节点)
        if 'enum' in 输入:
            if not 模式校验工具.是否普通json数组(输入['enum']):
                自身.抛作者错误(路径+'.enum 必须是标量数组')
            节点['enum']=list(输入['enum'])
        if 'const' in 输入:
            节点['const']=输入['const']

    def _核对作者键(自身,源:dict,路径:str,允许:list):
        '拒绝节点声明词表之外的作者专用键'
        for 键 in 源:
            if 键 not in 允许:
                自身.抛作者错误(f'{路径}.{键} 不在值模式 DSL 支持范围内')

    def _拷贝注解(自身,源:dict,目标:dict):
        '拷贝自有注解字段，交给原始模式边界校验'
        for 键 in 注解键表:
            if 键 in 源:
                目标[键]=源[键]

    def _装节点(自身,去向:编译去向,节点:dict):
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

    def _装属性表(自身,去向:编译去向,已编译:dict):
        '把已编译属性表装到根或所属对象节点上'
        if 去向.种类=='root':
            去向.持有者.输出格[:]=[已编译]
            return
        去向.目标['properties']=已编译['properties']


class 工具定义工具:
    '把作者声明的字典编译成可调用的工具定义，并编译与校验作者侧模式'
    @staticmethod
    def 值模式规格转json模式(规格:object)->dict:
        '把一条作者侧值模式编译成受强制的原始 JSON Schema 子集'
        模式节点=作者模式编译器().编译值模式(规格,'schema')
        模式校验工具.断言受支持(模式节点)
        return 模式节点

    @staticmethod
    def 参数模式规格转json模式(规格:object)->dict:
        '把隐式开放参数编译成原始 JSON Schema'
        已编译=作者模式编译器().编译属性表(规格,'parameters')
        模式节点={'type':'object','properties':已编译['properties']}
        if 已编译.get('required') is not None:
            模式节点['required']=已编译['required']
        模式校验工具.断言受支持(模式节点)
        return 模式节点

    @staticmethod
    def 校验参数(规格:object,参数:object)->tuple:
        '按隐式参数模式校验模型生成的参数'
        模式节点=工具定义工具.参数模式规格转json模式(规格)
        return 模式校验工具.校验值(模式节点,参数,'')

    @staticmethod
    def 定义工具(选项:dict)->工具定义:
        '把一个作者声明的字典编译成可调用的工具定义'
        超时=选项.get('timeoutMs')
        if 超时 is not None and not 是否正有限数(超时):
            raise json模式错误([f'定义工具({选项["name"]})：timeoutMs 必须是正的有限数'])
        输出=选项['output']
        return 工具定义(
            名称=选项['name'],
            说明=选项['description'],
            参数模式=工具定义工具.参数模式规格转json模式(选项['parameters']),
            输出模式=工具定义工具.值模式规格转json模式(输出['schema']),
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

