'''JSON Schema 受强制子集的判定、模式树检查与显式帧值校验。

模式节点本身是线协议白名单里的任意 JSON，仍按原键读写；本文件只提供
围绕它的纯操作。校验帧是不可变值，改写时整帧替换，因此帧表里每一格都是快照。
'''
from __future__ import annotations
from dataclasses import dataclass as 数据类
from dataclasses import replace as 替换
from ...基础设施.通用工具 import 是否有限数
from ...基础设施.通用工具 import 紧凑json编码
from ...工具.值 import 是否json值
from .异常 import json模式错误

__all__=(
    'json模式错误','模式校验工具',
)

约束关键字={'type','oneOf','properties','required','additionalProperties','items','enum','const'}
注解关键字={'description','title','default','examples'}
模式类型=('object','array','string','number','integer','boolean','null')
联合旁禁字=('properties','required','additionalProperties','items','enum','const')#JSON Schema：这些键不能与 oneOf 并列
宿主关键字={
    'properties':['object'],
    'required':['object'],
    'additionalProperties':['object'],
    'items':['array'],
    'enum':['string','number','integer','boolean','null'],
    'const':['string','number','integer','boolean','null'],
}

@数据类(frozen=True)
class 值子:
    '校验帧要下钻的模式节点、待校验值与诊断路径'
    节点:object
    待校验值:object
    路径:str

@数据类(frozen=True)
class 模式任务:
    '检查模式树的显式栈帧。离开帧不带路径，对象收尾才带属性表'
    种类:str
    节点:object
    路径:str=''
    属性表:object=None

@数据类(frozen=True)
class 值帧:
    '校验一对模式与待校验值的显式栈帧。子帧与违规都是元组，改写时整帧替换'
    节点:object
    待校验值:object
    路径:str
    阶段:str='起始'
    种类:object=None
    子帧列表:tuple=()
    子下标:int=0
    违规:tuple=()
    收尾违规:tuple=()
    命中:int=0


class 模式校验工具:
    '围绕 JSON Schema 子集的纯操作：记录判定、模式树检查与值校验'
    @staticmethod
    def 是否普通json记录(值:object)->bool:
        '普通记录。type 排除 dict 子类，JSON 不认奇异对象'
        return type(值) is dict

    @staticmethod
    def 仅可枚举字符串键(值:object)->bool:
        '记录是否只含自有可枚举字符串键'
        return all(isinstance(键,str) for 键 in 值)

    @staticmethod
    def 是否json模式记录(值:object)->bool:
        '检测键能在 JSON 投影中存活的普通模式记录'
        return 模式校验工具.是否普通json记录(值) and 模式校验工具.仅可枚举字符串键(值)

    @staticmethod
    def 是否普通json数组(值:object)->bool:
        '检测稠密普通数组，且无 JSON 看不见的装饰'
        if type(值) is not list:
            return False
        额外=getattr(值,'__dict__',None)
        if 额外 is not None and len(额外)>0:
            return False#JSON 序列化会丢掉列表上的额外自有属性
        return True

    @staticmethod
    def 标量匹配(类型名:str,值:object)->bool:
        '标量是否匹配所声明的模式类型'
        if 类型名=='string':
            return isinstance(值,str)
        if 类型名=='number':
            return 是否有限数(值)
        if 类型名=='integer':
            return 是否有限数(值) and 值==int(值)
        if 类型名=='boolean':
            return isinstance(值,bool)
        if 类型名=='null':
            return 值 is None
        raise ValueError('JSON Schema 类型名不认识：'+repr(类型名))

    @staticmethod
    def 转json(值:object)->str:
        '把值编成紧凑 JSON 文本'
        return 紧凑json编码(值)

    @staticmethod
    def 断言受支持(模式:object):
        '断言任意原始模式只用受强制子集'
        违规=模式树检查器().检查(模式,'schema')
        if len(违规)>0:
            raise json模式错误(违规)

    @staticmethod
    def 断言对象根(模式:object):
        '断言受强制子集，外加对象根约束'
        违规=模式树检查器().检查(模式,'schema')
        if len(违规)==0 and (not 模式校验工具.是否json模式记录(模式)
                or 'type' not in 模式 or 模式['type']!='object'):
            违规=违规+('schema.type 必须是 "object"（结构化输出以对象为根）',)
        if len(违规)>0:
            raise json模式错误(违规)

    @staticmethod
    def 校验值(模式:object,值:object,路径:str='value')->tuple:
        '按已断言的原始模式校验候选值'
        return 值校验器().校验(模式,值,路径)

    @staticmethod
    def 诊断路径(路径:str)->str:
        '空哨兵路径按校验器约定显示为 arguments'
        return 'arguments' if 路径=='' else 路径

    @staticmethod
    def 属性路径(路径:str,键:str)->str:
        '在隐式根上追加对象属性时不加前导点'
        return 键 if 路径=='' else f'{路径}.{键}'

    @staticmethod
    def 无损失败(路径:str)->tuple:
        '一个合法模式节点自有的泛型异常收容诊断'
        return ('"'+模式校验工具.诊断路径(路径)+'" 必须是无损 JSON 值',)

    @staticmethod
    def 检查标量(节点:dict,值:object,路径:str)->tuple:
        '原始类型检查之后校验一个标量节点的 enum 与 const'
        允许=节点['enum'] if 'enum' in 节点 else None
        if 允许 is not None and 值 not in 允许:
            return ('"'+模式校验工具.诊断路径(路径)+'" 必须是 '+模式校验工具.转json(允许)+' 之一',)
        if 'const' in 节点 and 值!=节点['const']:
            return ('"'+模式校验工具.诊断路径(路径)+'" 必须是 '+模式校验工具.转json(节点['const']),)
        return ()


class 模式树检查器:
    '用显式栈检查一棵原始模式树。已见表按对象身份记在途节点，离开时解除'
    def __init__(自身):
        '建空的违规表、在途表与任务表'
        自身.违规=[]
        自身.已见=set()
        自身.任务表=[]

    def 检查(自身,根:object,根路径:str)->tuple:
        '收集全部违规并交回元组'
        自身.违规=[]
        自身.已见=set()
        自身.任务表=[模式任务('进入',根,根路径)]
        while len(自身.任务表)>0:
            任务=自身.任务表.pop()
            match 任务.种类:
                case '离开':
                    自身.已见.discard(id(任务.节点))
                case '联合收尾':
                    自身._收联合(任务)
                case '对象收尾':
                    自身._收对象(任务)
                case _:
                    自身._进入(任务)
        return tuple(自身.违规)

    def _收联合(自身,任务:模式任务):
        '联合旁键不能与 oneOf 并列'
        for 键 in 联合旁禁字:
            if 键 in 任务.节点:
                自身.违规.append(f'{任务.路径}.{键} 不能与 oneOf 并列')

    def _收对象(自身,任务:模式任务):
        '属性模式走完后再校验仅对象字段'
        节点=任务.节点
        路径=任务.路径
        属性表=任务.属性表
        有必填='required' in 节点
        必填=节点.get('required') if 有必填 else None
        if 有必填:
            是字符串数组=(模式校验工具.是否普通json数组(必填)
                and all(isinstance(项,str) for 项 in 必填))
            if not 是字符串数组:
                自身.违规.append(f'{路径}.required 必须是字符串数组')
            else:
                已声明=属性表 if 模式校验工具.是否json模式记录(属性表) else {}
                for 键 in 必填:
                    if 键 not in 已声明:
                        自身.违规.append(f'{路径}.required 点名了不在 properties 中的 "{键}"')
        有额外='additionalProperties' in 节点
        if 有额外 and not isinstance(节点.get('additionalProperties'),bool):
            自身.违规.append(f'{路径}.additionalProperties 必须是布尔值')

    def _进入(自身,任务:模式任务):
        '拒绝非记录和环，再按受支持关键字分类并把子模式压回任务表'
        节点=任务.节点
        路径=任务.路径
        if not 模式校验工具.是否json模式记录(节点):
            自身.违规.append(路径+' 必须是模式对象')
            return
        节点身份=id(节点)
        if 节点身份 in 自身.已见:
            自身.违规.append(路径+' 存在循环引用')
            return
        自身.已见.add(节点身份)
        自身.任务表.append(模式任务('离开',节点))#离开帧弹出时才解除在途标记
        自身._查关键字(节点,路径)
        自身._查联合或类型(节点,路径)

    def _查关键字(自身,节点:dict,路径:str):
        '只接受子集关键字与注解，注解值必须是无损 JSON'
        for 键 in list(节点.keys()):
            if 键 in 约束关键字:
                continue
            if 键 in 注解关键字:
                if not 是否json值(节点[键]):
                    自身.违规.append(f'{路径}.{键} 注解必须是无损 JSON 数据')
                continue
            自身.违规.append(
                f'{路径}.{键} 不是受支持的关键字'
                '（子集：type/oneOf/properties/required/additionalProperties/items/enum/const 以及注解）'
            )
        if 'description' in 节点 and not isinstance(节点['description'],str):
            自身.违规.append(f'{路径}.description 必须是字符串')
        if 'title' in 节点 and not isinstance(节点['title'],str):
            自身.违规.append(f'{路径}.title 必须是字符串')

    def _查联合或类型(自身,节点:dict,路径:str):
        'type 与 oneOf 不能并存；两者都没有时旁键也不合法'
        有类型='type' in 节点
        有联合='oneOf' in 节点
        if 有类型 and 有联合:
            自身.违规.append(路径+' 不能同时声明 type 和 oneOf')
            return
        if not 有类型 and not 有联合:
            for 键 in 联合旁禁字:
                if 键 in 节点:
                    自身.违规.append(f'{路径}.{键} 需要 type 或 oneOf')
            return
        if 有联合:
            自身._压联合(节点,路径)
            return
        自身._压类型(节点,路径)

    def _压联合(自身,节点:dict,路径:str):
        '联合至少两支，子模式倒序压栈以保住原序'
        联合=节点.get('oneOf')
        自身.任务表.append(模式任务('联合收尾',节点,路径))
        if not 模式校验工具.是否普通json数组(联合) or len(联合)<2:
            自身.违规.append(f'{路径}.oneOf 必须是至少包含两个模式的数组')
            return
        下标=len(联合)-1
        while 下标>=0:
            自身.任务表.append(模式任务('进入',联合[下标],f'{路径}.oneOf[{下标}]'))
            下标-=1

    def _压类型(自身,节点:dict,路径:str):
        '按声明类型检查宿主关键字，并把子模式压回任务表'
        类型值=节点.get('type')
        if not isinstance(类型值,str) or 类型值 not in 模式类型:
            if isinstance(类型值,list):
                自身.违规.append(f'{路径}.type 必须是单个类型字符串（不支持类型数组）')
            else:
                自身.违规.append(f'{路径}.type 必须是 {"/".join(模式类型)} 之一')
            return
        for 键,宿主 in 宿主关键字.items():
            if 键 in 节点 and 类型值 not in 宿主:
                自身.违规.append(f'{路径}.{键} 不支持类型 "{类型值}"')
        if 类型值=='object':
            自身._压对象(节点,路径)
        elif 类型值=='array':
            if 'items' in 节点:
                自身.任务表.append(模式任务('进入',节点.get('items'),f'{路径}.items'))
        elif 类型值 in ('string','number','integer','boolean','null'):
            自身._查标量(节点,路径,类型值)
        else:
            raise ValueError('JSON Schema 类型值不认识：'+repr(类型值))

    def _压对象(自身,节点:dict,路径:str):
        '对象根收尾帧先行压入，属性子模式按倒序压栈'
        属性表=节点.get('properties') if 'properties' in 节点 else None
        自身.任务表.append(模式任务('对象收尾',节点,路径,属性表))
        if 'properties' not in 节点:
            return
        if not 模式校验工具.是否json模式记录(属性表):
            自身.违规.append(f'{路径}.properties 必须是模式对象表')
            return
        条目=list(属性表.items())
        下标=len(条目)-1
        while 下标>=0:
            项=条目[下标]
            if 项 is not None:
                自身.任务表.append(模式任务('进入',项[1],f'{路径}.properties.{项[0]}'))
            下标-=1

    def _查标量(自身,节点:dict,路径:str,类型值:str):
        '标量的 enum 与 const 必须与声明类型同型，且 const 落在 enum 内'
        有枚举='enum' in 节点
        允许=节点.get('enum') if 有枚举 else None
        枚举合法=(模式校验工具.是否普通json数组(允许) and len(允许)>0
            and all(模式校验工具.标量匹配(类型值,项) for 项 in 允许))
        if 有枚举 and not 枚举合法:
            自身.违规.append(f'{路径}.enum 必须是非空的 {类型值} 值数组')
        有常量='const' in 节点
        声明常量=节点.get('const') if 有常量 else None
        if not 有常量:
            return
        if not 模式校验工具.标量匹配(类型值,声明常量):
            自身.违规.append(f'{路径}.const 必须是 {类型值} 值')
        elif 枚举合法 and 声明常量 not in 允许:
            自身.违规.append(f'{路径}.const 在与 enum 同时声明时必须是 {路径}.enum 之一')


class 值校验器:
    '用显式帧校验一对可信的模式与值。子帧跑完才收尾，帧表就是调用栈'
    def __init__(自身):
        '建空帧表与空根结果'
        自身.帧表=[]
        自身.根结果=None

    def 校验(自身,模式:object,值:object,路径:str)->tuple:
        '按模式校验值，交回违规元组'
        自身.帧表=[值帧(节点=模式,待校验值=值,路径=路径)]
        自身.根结果=None
        while len(自身.帧表)>0:
            帧=自身.帧表[-1]
            if 帧.阶段=='子':
                自身._走子阶段(帧)
            else:
                自身._走起始阶段(帧)
        if 自身.根结果 is None:
            return 模式校验工具.无损失败(路径)
        return 自身.根结果

    def _改帧(自身,**关键字参数:object)->值帧:
        '冻结帧不能改字段，写回栈顶后下一轮才读得到'
        新帧=替换(自身.帧表[-1],**关键字参数)
        自身.帧表[-1]=新帧
        return 新帧

    def _接收(自身,结果:object):
        '把子结果交给父帧；父帧是联合时只数命中'
        if len(自身.帧表)==0:
            自身.根结果=tuple(结果)
            return
        父=自身.帧表[-1]
        if 父.种类=='oneOf':
            if len(结果)==0:
                自身._改帧(命中=父.命中+1)
            return
        自身._改帧(违规=父.违规+tuple(结果))

    def _结束(自身,结果:object):
        '弹出当前帧并把结果交给父帧'
        自身.帧表.pop()
        自身._接收(结果)

    def _走子阶段(自身,帧:值帧):
        '子帧没跑完就继续压栈；跑完后联合要求恰好一支，对象与数组再查无损'
        if 帧.子下标<len(帧.子帧列表):
            子=帧.子帧列表[帧.子下标]
            if 子 is None:
                raise json模式错误(['缺少模式值子帧'])
            自身._改帧(子下标=帧.子下标+1)
            自身.帧表.append(值帧(节点=子.节点,待校验值=子.待校验值,路径=子.路径))
            return
        if 帧.种类=='oneOf':
            if 帧.命中==1:
                自身._结束(())
            else:
                自身._结束((f'"{模式校验工具.诊断路径(帧.路径)}" 必须恰好匹配一个 oneOf 分支（匹配了 {帧.命中} 个）',))
            return
        违规=帧.违规+帧.收尾违规
        if len(违规)>0:
            自身._结束(违规)
        elif 帧.种类=='object':
            自身._结束(() if 是否json值(帧.待校验值) else ('"'+模式校验工具.诊断路径(帧.路径)+'" 必须是无损 JSON 对象',))
        else:
            自身._结束(() if 是否json值(帧.待校验值) else ('"'+模式校验工具.诊断路径(帧.路径)+'" 必须是稠密的无损 JSON 数组',))

    def _走起始阶段(自身,帧:值帧):
        '起始阶段按 oneOf 或 type 压子帧，标量在本帧结束'
        节点=帧.节点
        联合=节点['oneOf'] if 'oneOf' in 节点 else None
        if 联合 is not None:
            自身._改帧(
                种类='oneOf',
                子帧列表=tuple(值子(支,帧.待校验值,帧.路径) for 支 in 联合),
                阶段='子',
            )
            return
        节点类型=节点['type'] if 'type' in 节点 else None
        if 节点类型 is None:
            自身._结束(() if 是否json值(帧.待校验值) else 模式校验工具.无损失败(帧.路径))
            return
        if 节点类型=='object':
            自身._进对象(帧)
        elif 节点类型=='array':
            自身._进数组(帧)
        elif 节点类型=='string':
            自身._收标量(帧,isinstance(帧.待校验值,str),'必须是字符串')
        elif 节点类型=='number':
            自身._进数字(帧)
        elif 节点类型=='integer':
            是整数=是否有限数(帧.待校验值) and 帧.待校验值==int(帧.待校验值)
            自身._收标量(帧,是整数,'必须是整数')
        elif 节点类型=='boolean':
            自身._收标量(帧,isinstance(帧.待校验值,bool),'必须是布尔值')
        elif 节点类型=='null':
            自身._收标量(帧,帧.待校验值 is None,'必须是 null')
        else:
            自身._结束(('JSON Schema 节点类型不认识：'+repr(节点类型),))

    def _进对象(自身,帧:值帧):
        '对象先查必填与额外属性，再为已出现属性压子帧'
        if not 模式校验工具.是否普通json记录(帧.待校验值):
            自身._结束(('"'+模式校验工具.诊断路径(帧.路径)+'" 必须是对象',))
            return
        节点=帧.节点
        属性表=节点['properties'] if 'properties' in 节点 else {}
        违规=()
        必填=节点['required'] if 'required' in 节点 else ()
        for 键 in 必填:
            if 键 not in 帧.待校验值:
                违规=违规+('缺少必填属性 "'+模式校验工具.属性路径(帧.路径,键)+'"',)
        子表=[]
        for 键,子模式 in 属性表.items():
            if 键 not in 帧.待校验值:
                continue
            子表.append(值子(子模式,帧.待校验值[键],模式校验工具.属性路径(帧.路径,键)))
        收尾违规=()
        if 'additionalProperties' in 节点 and 节点['additionalProperties'] is False:
            for 键 in 帧.待校验值.keys():
                if 键 not in 属性表:
                    收尾违规=收尾违规+(
                        '"'+模式校验工具.属性路径(帧.路径,键)+'" 不是已声明的属性（additionalProperties: false）',
                    )
        自身._改帧(
            种类='object',子帧列表=tuple(子表),子下标=0,
            违规=违规,收尾违规=收尾违规,阶段='子',
        )

    def _进数组(自身,帧:值帧):
        '数组为每个元素压一帧'
        if not isinstance(帧.待校验值,list):
            自身._结束(('"'+模式校验工具.诊断路径(帧.路径)+'" 必须是数组',))
            return
        元素=帧.节点['items'] if 'items' in 帧.节点 else None
        子表=()
        if 元素 is not None:
            子表=tuple(值子(元素,项,f'{帧.路径}[{下标}]') for 下标,项 in enumerate(帧.待校验值))
        自身._改帧(种类='array',子帧列表=子表,子下标=0,违规=(),阶段='子')

    def _进数字(自身,帧:值帧):
        '数字排除布尔与 NaN、无穷，再查 enum 与 const'
        if isinstance(帧.待校验值,bool) or not isinstance(帧.待校验值,(int,float)):
            自身._结束(('"'+模式校验工具.诊断路径(帧.路径)+'" 必须是数字',))
            return
        if not 是否有限数(帧.待校验值):
            自身._结束(('"'+模式校验工具.诊断路径(帧.路径)+'" 必须是有限的 JSON 数字',))
            return
        自身._结束(模式校验工具.检查标量(帧.节点,帧.待校验值,帧.路径))

    def _收标量(自身,帧:值帧,类型相符:bool,类型文案:str):
        '类型相符就查 enum 与 const，否则报类型'
        if not 类型相符:
            自身._结束(('"'+模式校验工具.诊断路径(帧.路径)+'" '+类型文案,))
            return
        自身._结束(模式校验工具.检查标量(帧.节点,帧.待校验值,帧.路径))
