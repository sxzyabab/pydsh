from dataclasses import dataclass as 数据类
from dataclasses import replace as 替换
from ...基础设施.通用工具 import 是否有限json数字
from ...基础设施.通用工具 import 紧凑json编码

from ...工具.值 import 是否json值
from .异常 import json模式错误

__all__=(
    'json模式错误','断言受支持json模式','断言对象json模式','校验json模式值',
    '是否json模式记录','是否普通json数组','转json',
)

约束关键字={'type','oneOf','properties','required','additionalProperties','items','enum','const'}
注解关键字={'description','title','default','examples'}
模式类型=('object','array','string','number','integer','boolean','null')
联合旁禁字=('properties','required','additionalProperties','items','enum','const')#JSON Schema：这些键不能与 oneOf 并列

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
    路径:object=None
    属性表:object=None

@数据类(frozen=True)
class 值帧:
    '校验一对模式与待校验值的显式栈帧。种类在进入容器后才填'
    节点:object
    待校验值:object
    路径:str
    收住:bool
    阶段:str
    子帧列表:list
    子下标:int
    违规:list
    收尾违规:list
    命中:int
    种类:object

def 是否普通json记录(值):
    return type(值) is dict#type 排除 dict 子类，JSON 不认奇异对象

def 仅可枚举字符串键(值):
    '记录是否只含自有可枚举字符串键'
    return all(isinstance(键,str) for 键 in 值)

def 是否json模式记录(值):
    '检测键能在 JSON 投影中存活的普通模式记录'
    return 是否普通json记录(值) and 仅可枚举字符串键(值)

def 是否普通json数组(值):
    '检测稠密普通数组，且无 JSON 看不见的装饰'
    if type(值) is not list:
        return False
    额外=getattr(值,'__dict__',None)
    if 额外 is not None and len(额外)>0:
        return False#JSON 序列化会丢掉列表上的额外自有属性
    return True

def 标量匹配(类型名,值):
    '标量是否匹配所声明的模式类型'
    if 类型名=='string':
        return isinstance(值,str)
    if 类型名=='number':
        return 是否有限json数字(值)
    if 类型名=='integer':
        return 是否有限json数字(值) and 值==int(值)
    if 类型名=='boolean':
        return isinstance(值,bool)
    if 类型名=='null':
        return 值 is None
    raise ValueError('JSON Schema 类型名不认识：'+repr(类型名))

def 检查对象模式收尾(节点,路径,属性表,违规):
    '属性模式走完后再校验仅对象字段'
    有必填='required' in 节点
    必填=节点.get('required') if 有必填 else None
    if 有必填:
        if not 是否普通json数组(必填) or any(not isinstance(项,str) for 项 in 必填):
            违规.append(路径+'.required 必须是字符串数组')
        else:
            已声明=属性表 if 是否json模式记录(属性表) else {}
            for 键 in 必填:
                if 键 not in 已声明:
                    违规.append(路径+'.required 点名了不在 properties 中的 "'+键+'"')
    if 'additionalProperties' in 节点 and not isinstance(节点.get('additionalProperties'),bool):
        违规.append(路径+'.additionalProperties 必须是布尔值')

def 检查模式节点(根,根路径,违规,已见):
    '收集一棵原始模式树的全部违规，不使用调用栈'
    任务表=[模式任务(种类='进入',节点=根,路径=根路径)]
    任务=任务表.pop() if 任务表 else None
    while 任务 is not None:
        # 离开、联合收尾、对象收尾先收口，进入帧留到后面
        if 任务.种类=='离开':
            已见.discard(id(任务.节点))
            任务=任务表.pop() if 任务表 else None
            continue
        if 任务.种类=='联合收尾':
            for 键 in 联合旁禁字:
                if 键 in 任务.节点:
                    违规.append(任务.路径+'.'+键+' 不能与 oneOf 并列')
            任务=任务表.pop() if 任务表 else None
            continue
        if 任务.种类=='对象收尾':
            检查对象模式收尾(任务.节点,任务.路径,任务.属性表,违规)
            任务=任务表.pop() if 任务表 else None
            continue
        # 进入时拒绝非记录和环，再按受支持关键字分类
        节点=任务.节点
        路径=任务.路径
        if not 是否json模式记录(节点):
            违规.append(路径+' 必须是模式对象')
            任务=任务表.pop() if 任务表 else None
            continue
        if id(节点) in 已见:
            违规.append(路径+' 存在循环引用')
            任务=任务表.pop() if 任务表 else None
            continue
        已见.add(id(节点))
        任务表.append(模式任务(种类='离开',节点=节点))#离开帧弹出时才解除在途标记
        for 键 in list(节点.keys()):
            if 键 in 约束关键字:
                continue
            if 键 in 注解关键字:
                if not 是否json值(节点[键]):
                    违规.append(路径+'.'+键+' 注解必须是无损 JSON 数据')
                continue
            违规.append(路径+'.'+键+' 不是受支持的关键字（子集：type/oneOf/properties/required/additionalProperties/items/enum/const 以及注解）')
        if 'description' in 节点 and not isinstance(节点['description'],str):
            违规.append(路径+'.description 必须是字符串')
        if 'title' in 节点 and not isinstance(节点['title'],str):
            违规.append(路径+'.title 必须是字符串')
        # type 与 oneOf 不能并存；两者都没有时旁键也不合法
        有类型='type' in 节点
        有联合='oneOf' in 节点
        if 有类型 and 有联合:
            违规.append(路径+' 不能同时声明 type 和 oneOf')
            任务=任务表.pop() if 任务表 else None
            continue
        if not 有类型 and not 有联合:
            for 键 in 联合旁禁字:
                if 键 in 节点:
                    违规.append(路径+'.'+键+' 需要 type 或 oneOf')
            任务=任务表.pop() if 任务表 else None
            continue
        if 有联合:
            联合=节点.get('oneOf')
            任务表.append(模式任务(种类='联合收尾',节点=节点,路径=路径))
            if not 是否普通json数组(联合) or len(联合)<2:
                违规.append(路径+'.oneOf 必须是至少包含两个模式的数组')
            else:
                下标=len(联合)-1#栈弹出会反序，倒序压入才能保住原序
                while 下标>=0:
                    任务表.append(模式任务(种类='进入',节点=联合[下标],路径=路径+'.oneOf['+str(下标)+']'))
                    下标-=1
            任务=任务表.pop() if 任务表 else None
            continue
        # 按声明类型检查宿主关键字，并把子模式压回任务表
        类型值=节点.get('type')
        if not isinstance(类型值,str) or 类型值 not in 模式类型:
            if isinstance(类型值,list):
                违规.append(路径+'.type 必须是单个类型字符串（不支持类型数组）')
            else:
                违规.append(路径+'.type 必须是 '+'/'.join(模式类型)+' 之一')
            任务=任务表.pop() if 任务表 else None
            continue
        允许宿主={
            'properties':['object'],
            'required':['object'],
            'additionalProperties':['object'],
            'items':['array'],
            'enum':['string','number','integer','boolean','null'],
            'const':['string','number','integer','boolean','null'],
        }
        for 键,宿主 in 允许宿主.items():
            if 键 in 节点 and 类型值 not in 宿主:
                违规.append(路径+'.'+键+' 不支持类型 "'+类型值+'"')
        if 类型值=='object':
            属性表=节点.get('properties') if 'properties' in 节点 else None
            任务表.append(模式任务(种类='对象收尾',节点=节点,路径=路径,属性表=属性表))
            if 'properties' in 节点:
                if not 是否json模式记录(属性表):
                    违规.append(路径+'.properties 必须是模式对象表')
                else:
                    条目=list(属性表.items())
                    下标=len(条目)-1
                    while 下标>=0:
                        项=条目[下标]
                        if 项 is not None:
                            任务表.append(模式任务(种类='进入',节点=项[1],路径=路径+'.properties.'+项[0]))
                        下标-=1
        elif 类型值=='array':
            if 'items' in 节点:
                任务表.append(模式任务(种类='进入',节点=节点.get('items'),路径=路径+'.items'))
        elif 类型值 in ('string','number','integer','boolean','null'):
            有枚举='enum' in 节点
            允许=节点.get('enum') if 有枚举 else None
            枚举合法=是否普通json数组(允许) and len(允许)>0 and all(标量匹配(类型值,项) for 项 in 允许)
            if 有枚举 and not 枚举合法:
                违规.append(路径+'.enum 必须是非空的 '+类型值+' 值数组')
            有常量='const' in 节点
            声明常量=节点.get('const') if 有常量 else None
            常量合法=标量匹配(类型值,声明常量)
            if 有常量:
                if not 常量合法:
                    违规.append(路径+'.const 必须是 '+类型值+' 值')
                elif 枚举合法 and 声明常量 not in 允许:
                    违规.append(路径+'.const 在与 enum 同时声明时必须是 '+路径+'.enum 之一')
        else:
            raise ValueError('JSON Schema 类型值不认识：'+repr(类型值))
        任务=任务表.pop() if 任务表 else None

def 断言受支持json模式(模式):
    '断言任意原始模式只用受强制子集'
    违规=[]
    检查模式节点(模式,'schema',违规,set())
    if len(违规)>0:
        raise json模式错误(违规)

def 断言对象json模式(模式):
    '断言受强制子集，外加对象根约束'
    违规=[]
    检查模式节点(模式,'schema',违规,set())
    if len(违规)==0 and (not 是否json模式记录(模式) or 'type' not in 模式 or 模式['type']!='object'):
        违规.append('schema.type 必须是 "object"（结构化输出以对象为根）')
    if len(违规)>0:
        raise json模式错误(违规)

def 诊断路径(路径):
    '空哨兵路径按校验器约定显示为 arguments'
    return 'arguments' if 路径=='' else 路径

def 属性路径(路径,键):
    '在隐式根上追加对象属性时不加前导点'
    return 键 if 路径=='' else 路径+'.'+键

def 无损失败(路径):
    '一个合法模式节点自有的泛型异常收容诊断'
    return ['"'+诊断路径(路径)+'" 必须是无损 JSON 值']

def 追加违规(目标,来源):
    '追加诊断，避免把可能很宽的子结果展开成调用参数'
    for 项 in 来源:
        目标.append(项)

def 建值帧(节点,值,路径):
    '用空聚合状态初始化一帧校验'
    return 值帧(
        节点=节点,待校验值=值,路径=路径,收住=False,阶段='起始',
        子帧列表=[],子下标=0,违规=[],收尾违规=[],命中=0,种类=None,
    )

def 检查标量值(节点,值,路径):
    '原始类型检查之后校验一个标量节点'
    允许=节点['enum'] if 'enum' in 节点 else None
    if 允许 is not None and 值 not in 允许:
        return ['"'+诊断路径(路径)+'" 必须是 '+转json(允许)+' 之一']
    if 'const' in 节点 and 值!=节点['const']:
        return ['"'+诊断路径(路径)+'" 必须是 '+转json(节点['const'])]
    return []

def 检查值(模式,值,路径):
    '用显式帧而非递归调用校验一对可信模式/值'
    帧表=[建值帧(模式,值,路径)]
    根结果=None
    def 改帧(帧,**关键字参数):
        '冻结帧不能改字段，写回栈顶后下一轮才读得到'
        新帧=替换(帧,**关键字参数)
        帧表[-1]=新帧
        return 新帧
    def 接收(结果):
        '把子结果交给父帧'
        nonlocal 根结果
        if len(帧表)==0:
            根结果=结果
            return
        父=帧表[-1]
        if 父.种类=='oneOf':
            if len(结果)==0:
                改帧(父,命中=父.命中+1)
        else:
            追加违规(父.违规,结果)
    def 结束(结果):
        '结束当前帧'
        帧表.pop()
        接收(结果)
    while len(帧表)>0:
        帧=帧表[-1]
        try:
            # 子阶段：子帧跑完后，oneOf 要恰好一支，对象和数组再查无损
            if 帧.阶段=='子':
                if 帧.子下标<len(帧.子帧列表):
                    子=帧.子帧列表[帧.子下标]
                    if 子 is None:
                        raise json模式错误(['缺少模式值子帧'])
                    改帧(帧,子下标=帧.子下标+1)
                    帧表.append(建值帧(子.节点,子.待校验值,子.路径))
                    continue
                if 帧.种类=='oneOf':
                    结束([] if 帧.命中==1 else ['"'+诊断路径(帧.路径)+'" 必须恰好匹配一个 oneOf 分支（匹配了 '+str(帧.命中)+' 个）'])
                    continue
                追加违规(帧.违规,帧.收尾违规)
                if len(帧.违规)>0:
                    结束(帧.违规)
                elif 帧.种类=='object':
                    结束([] if 是否json值(帧.待校验值) else ['"'+诊断路径(帧.路径)+'" 必须是无损 JSON 对象'])
                else:
                    结束([] if 是否json值(帧.待校验值) else ['"'+诊断路径(帧.路径)+'" 必须是稠密的无损 JSON 数组'])
                continue
            # 起始阶段按 oneOf 或 type 压子帧，标量在本帧结束
            节点类型=帧.节点['type'] if 'type' in 帧.节点 else None
            联合=帧.节点['oneOf'] if 'oneOf' in 帧.节点 else None
            if 联合 is not None:
                改帧(
                    帧,种类='oneOf',
                    子帧列表=[值子(支,帧.待校验值,帧.路径) for 支 in 联合],
                    子下标=0,命中=0,阶段='子',
                )
                continue
            if 节点类型 is None:
                结束([] if 是否json值(帧.待校验值) else 无损失败(帧.路径))
                continue
            if 节点类型=='object':
                if not 是否普通json记录(帧.待校验值):
                    结束(['"'+诊断路径(帧.路径)+'" 必须是对象'])
                    continue
                属性表=帧.节点['properties'] if 'properties' in 帧.节点 else {}
                违规=[]
                必填=帧.节点['required'] if 'required' in 帧.节点 else []
                for 键 in 必填:
                    if 键 not in 帧.待校验值:
                        违规.append('缺少必填属性 "'+属性路径(帧.路径,键)+'"')
                子表=[]
                for 键,子模式 in 属性表.items():
                    if 键 not in 帧.待校验值:
                        continue
                    子表.append(值子(子模式,帧.待校验值[键],属性路径(帧.路径,键)))
                收尾违规=[]
                if 'additionalProperties' in 帧.节点 and 帧.节点['additionalProperties'] is False:
                    for 键 in 帧.待校验值.keys():
                        if 键 not in 属性表:
                            收尾违规.append('"'+属性路径(帧.路径,键)+'" 不是已声明的属性（additionalProperties: false）')
                改帧(
                    帧,种类='object',子帧列表=子表,子下标=0,
                    违规=违规,收尾违规=收尾违规,阶段='子',
                )
            elif 节点类型=='array':
                if not isinstance(帧.待校验值,list):
                    结束(['"'+诊断路径(帧.路径)+'" 必须是数组'])
                    continue
                元素=帧.节点['items'] if 'items' in 帧.节点 else None
                子表=[] if 元素 is None else [值子(元素,项,帧.路径+'['+str(下标)+']') for 下标,项 in enumerate(帧.待校验值)]
                改帧(帧,种类='array',子帧列表=子表,子下标=0,违规=[],阶段='子')
            elif 节点类型=='string':
                结束(检查标量值(帧.节点,帧.待校验值,帧.路径) if isinstance(帧.待校验值,str) else ['"'+诊断路径(帧.路径)+'" 必须是字符串'])
            elif 节点类型=='number':
                if not isinstance(帧.待校验值,(int,float)) or isinstance(帧.待校验值,bool):
                    结束(['"'+诊断路径(帧.路径)+'" 必须是数字'])
                elif not 是否有限json数字(帧.待校验值):
                    结束(['"'+诊断路径(帧.路径)+'" 必须是有限的 JSON 数字'])
                else:
                    结束(检查标量值(帧.节点,帧.待校验值,帧.路径))
            elif 节点类型=='integer':
                if not 是否有限json数字(帧.待校验值) or 帧.待校验值!=int(帧.待校验值):
                    结束(['"'+诊断路径(帧.路径)+'" 必须是整数'])
                else:
                    结束(检查标量值(帧.节点,帧.待校验值,帧.路径))
            elif 节点类型=='boolean':
                结束(检查标量值(帧.节点,帧.待校验值,帧.路径) if isinstance(帧.待校验值,bool) else ['"'+诊断路径(帧.路径)+'" 必须是布尔值'])
            elif 节点类型=='null':
                结束(检查标量值(帧.节点,帧.待校验值,帧.路径) if 帧.待校验值 is None else ['"'+诊断路径(帧.路径)+'" 必须是 null'])
            else:
                结束('JSON Schema 节点类型不认识：'+repr(节点类型))
        except Exception as 错误:
            # 异常沿帧上溯，直到带收住标记的帧，否则原样抛出
            失败=帧表.pop() if 帧表 else None
            while 失败 is not None and not 失败.收住:
                失败=帧表.pop() if 帧表 else None
            if 失败 is None:
                raise 错误
            接收(无损失败(失败.路径))
    return 根结果 if 根结果 is not None else 无损失败(路径)

def 校验json模式值(模式,值,路径='value'):
    '按已断言的原始模式校验候选值'
    return 检查值(模式,值,路径)

def 转json(值):
    '把值编成紧凑 JSON 文本'
    return 紧凑json编码(值)

