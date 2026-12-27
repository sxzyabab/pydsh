'字段类型要求：把线上 JSON 值检查成 Python 值，写出时反向转换。类型由字段注解给出，约束由字段行给出'
from __future__ import annotations
from dataclasses import dataclass as 数据类
from math import isfinite as 是有限数
from types import NoneType as 空类型,UnionType as 联合类型
from typing import Union as 联合,get_args as 取参数,get_origin as 取来源,Literal
from .json值 import 快照json值

class 任意json:
    '任意 JSON 值标记类型。Python 没有对应的内置类型'
    __slots__=()

class 未出现:
    '键在载荷里没有出现。null 是值，这个不是'
    __slots__=()

    def __repr__(自身)->str:
        return '缺席'

缺席=未出现()#可缺席字段的默认值，判断一律用 is

@数据类(frozen=True)
class 字段规则:
    '字段行上的约束。未写的项保持默认值'
    最小值:object=None
    最大值:object=None
    正数:bool=False
    最小长度:object=None
    最大长度:object=None
    首尾无空白:bool=False
    校验:object=None
    元素最小值:object=None
    元素最大值:object=None
    元素正数:bool=False
    元素最小长度:object=None
    元素最大长度:object=None
    元素首尾无空白:bool=False

    def 使用集合(自身)->set:
        '列出字段行上实际写了的约束名'
        已用=set()
        if 自身.最小值 is not None:
            已用.add('最小值')
        if 自身.最大值 is not None:
            已用.add('最大值')
        if 自身.正数:
            已用.add('正数')
        if 自身.最小长度 is not None:
            已用.add('最小长度')
        if 自身.最大长度 is not None:
            已用.add('最大长度')
        if 自身.首尾无空白:
            已用.add('首尾无空白')
        if 自身.校验 is not None:
            已用.add('校验')
        if 自身.元素最小值 is not None:
            已用.add('元素最小值')
        if 自身.元素最大值 is not None:
            已用.add('元素最大值')
        if 自身.元素正数:
            已用.add('元素正数')
        if 自身.元素最小长度 is not None:
            已用.add('元素最小长度')
        if 自身.元素最大长度 is not None:
            已用.add('元素最大长度')
        if 自身.元素首尾无空白:
            已用.add('元素首尾无空白')
        return 已用

class 要求:
    '字段类型要求基类'
    支持约束=frozenset()

    def 检查规则(自身,规则:字段规则,归属:str):
        '确认字段约束适用于本类型'
        多余=规则.使用集合()-自身.支持约束-{'校验'}
        if len(多余)>0:
            raise TypeError(f'{归属} 的类型不支持约束：'+'、'.join(sorted(多余)))

    def 检查(自身,值:object,字段名:str,错误类:type,规则:字段规则)->object:
        '把线上 JSON 值检查成 Python 值'
        raise NotImplementedError('子类必须实现 检查')

    def 检查已构造(自身,值:object,字段名:str,错误类:type,规则:字段规则)->object:
        '直接构造时检查已经转换好的值'
        return 自身.检查(值,字段名,错误类,规则)

    def 写出(自身,值:object,字段名:str,错误类:type,规则:字段规则)->object:
        '把 Python 值写回 JSON 值并再检查一次'
        return 自身.检查(值,字段名,错误类,规则)

    def 模式节点(自身)->dict:
        '这一类型在模型可见参数表里的模式节点'
        return {}

    def 应用校验(自身,值:object,字段名:str,错误类:type,规则:字段规则)->object:
        '运行字段行上的自定义校验；返回新值时替换，返回空时不变'
        if 规则.校验 is None:
            return 值
        try:
            结果=规则.校验(值)
        except ValueError as 错误:
            raise 错误类(f'{字段名}（{值!r}）{错误}') from None
        if 结果 is None:
            return 值
        return 结果

class 文本要求(要求):
    '字符串字段'
    支持约束=frozenset(('最小长度','最大长度','首尾无空白'))

    def 模式节点(自身)->dict:
        return {'type':'string'}

    def 检查(自身,值:object,字段名:str,错误类:type,规则:字段规则)->object:
        if not isinstance(值,str):
            raise 错误类(f'{字段名}（{值!r}）必须是字符串')
        if 规则.首尾无空白 and 值!=值.strip():
            raise 错误类(f'{字段名} 首尾不能有空白')
        if 规则.最小长度 is not None and len(值)<规则.最小长度:
            raise 错误类(f'{字段名} 至少 {规则.最小长度} 个字符')
        if 规则.最大长度 is not None and len(值)>规则.最大长度:
            raise 错误类(f'{字段名} 至多 {规则.最大长度} 个字符')
        return 自身.应用校验(值,字段名,错误类,规则)

class 整数要求(要求):
    '整数字段：只收整数，拒绝布尔与浮点'
    支持约束=frozenset(('最小值','最大值'))

    def 模式节点(自身)->dict:
        return {'type':'integer'}

    def 说明(自身,规则:字段规则)->str:
        '给出值域的中文描述'
        if 规则.最小值==1 and 规则.最大值 is None:
            return '正整数'
        if 规则.最小值==0 and 规则.最大值 is None:
            return '非负整数'
        if 规则.最小值 is not None and 规则.最大值 is not None:
            return f'{规则.最小值} 到 {规则.最大值} 的整数'
        if 规则.最小值 is not None:
            return f'不小于 {规则.最小值} 的整数'
        if 规则.最大值 is not None:
            return f'不大于 {规则.最大值} 的整数'
        return '整数'

    def 检查(自身,值:object,字段名:str,错误类:type,规则:字段规则)->object:
        if isinstance(值,bool) or not isinstance(值,int):
            raise 错误类(f'{字段名}（{值!r}）必须是{自身.说明(规则)}')
        if 规则.最小值 is not None and 值<规则.最小值:
            raise 错误类(f'{字段名}（{值!r}）必须是{自身.说明(规则)}')
        if 规则.最大值 is not None and 值>规则.最大值:
            raise 错误类(f'{字段名}（{值!r}）必须是{自身.说明(规则)}')
        return 自身.应用校验(值,字段名,错误类,规则)

class 数字要求(要求):
    '有限数字字段：收整数或浮点，拒绝布尔，交出浮点'
    支持约束=frozenset(('最小值','最大值','正数'))

    def 模式节点(自身)->dict:
        return {'type':'number'}

    def 说明(自身,规则:字段规则)->str:
        '给出数字要求的中文描述'
        if 规则.正数:
            return '正数'
        return '有限数字'

    def 检查(自身,值:object,字段名:str,错误类:type,规则:字段规则)->float:
        if isinstance(值,bool) or not isinstance(值,(int,float)):
            raise 错误类(f'{字段名}（{值!r}）必须是{自身.说明(规则)}')
        if isinstance(值,float) and not 是有限数(值):
            raise 错误类(f'{字段名}（{值!r}）必须是{自身.说明(规则)}')
        if 规则.正数 and 值<=0:
            raise 错误类(f'{字段名}（{值!r}）必须是正数')
        if 规则.最小值 is not None and 值<规则.最小值:
            raise 错误类(f'{字段名}（{值!r}）必须是{自身.说明(规则)}')
        if 规则.最大值 is not None and 值>规则.最大值:
            raise 错误类(f'{字段名}（{值!r}）必须是{自身.说明(规则)}')
        return float(自身.应用校验(float(值),字段名,错误类,规则))

class 布尔要求(要求):
    '布尔字段：只收 True 或 False'

    def 模式节点(自身)->dict:
        return {'type':'boolean'}

    def 检查(自身,值:object,字段名:str,错误类:type,规则:字段规则)->object:
        if not isinstance(值,bool):
            raise 错误类(f'{字段名}（{值!r}）必须是布尔')
        return 自身.应用校验(值,字段名,错误类,规则)

class 字面量要求(要求):
    '字面量字段：只收声明过的那几个值，模型侧同时拿到 enum'
    def __init__(自身,取值:tuple):
        '记下允许值'
        自身.取值=tuple(取值)

    def 模式节点(自身)->dict:
        return {'enum':list(自身.取值)}

    def 检查(自身,值:object,字段名:str,错误类:type,规则:字段规则)->object:
        if not any(值==项 and type(值) is type(项) for 项 in 自身.取值):
            raise 错误类(f'{字段名}（{值!r}）必须是 '+'、'.join(str(项) for 项 in 自身.取值)+' 之一')
        return 自身.应用校验(值,字段名,错误类,规则)

class 元组要求(要求):
    '元组字段：线上是数组，内部收成元组，可限定长度与元素约束'
    支持约束=frozenset((
        '最小长度','最大长度',
        '元素最小值','元素最大值','元素正数',
        '元素最小长度','元素最大长度','元素首尾无空白',
    ))

    def __init__(自身,元素:要求|None=None):
        '记下元素类型要求；缺席时不检查元素'
        自身.元素=元素

    def 模式节点(自身)->dict:
        return {'type':'array','items':{} if 自身.元素 is None else 自身.元素.模式节点()}

    @staticmethod
    def 元素规则(规则:字段规则)->字段规则:
        '把字段行上的元素约束转成元素自己的规则'
        return 字段规则(
            最小值=规则.元素最小值,
            最大值=规则.元素最大值,
            正数=规则.元素正数,
            最小长度=规则.元素最小长度,
            最大长度=规则.元素最大长度,
            首尾无空白=规则.元素首尾无空白,
        )

    def 检查规则(自身,规则:字段规则,归属:str):
        '元素约束交给元素类型再确认'
        super().检查规则(规则,归属)
        if 自身.元素 is not None:
            自身.元素.检查规则(自身.元素规则(规则),归属+' 的元素')
        elif len(自身.元素规则(规则).使用集合())>0:
            raise TypeError(f'{归属} 没有元素类型，不能写元素约束')

    def 检查(自身,值:object,字段名:str,错误类:type,规则:字段规则)->tuple:
        if not isinstance(值,list):
            raise 错误类(f'{字段名}（{值!r}）必须是数组')
        return 自身.收(值,字段名,错误类,规则,False)

    def 检查已构造(自身,值:object,字段名:str,错误类:type,规则:字段规则)->tuple:
        if not isinstance(值,(tuple,list)):
            raise 错误类(f'{字段名} 必须是元组')
        return 自身.收(值,字段名,错误类,规则,True)

    def 收(自身,值:object,字段名:str,错误类:type,规则:字段规则,已构造:bool)->tuple:
        '检查长度与每个元素，交回元组'
        if 规则.最小长度 is not None and len(值)<规则.最小长度:
            raise 错误类(f'{字段名} 至少要有 {规则.最小长度} 项')
        if 规则.最大长度 is not None and len(值)>规则.最大长度:
            raise 错误类(f'{字段名} 至多只能有 {规则.最大长度} 项')
        if 自身.元素 is None:
            return tuple(值)
        元素规则=自身.元素规则(规则)
        结果=[]
        for 下标,项 in enumerate(值):
            子名=f'{字段名}[{下标}]'
            if 已构造:
                结果.append(自身.元素.检查已构造(项,子名,错误类,元素规则))
            else:
                结果.append(自身.元素.检查(项,子名,错误类,元素规则))
        return tuple(结果)

    def 写出(自身,值:object,字段名:str,错误类:type,规则:字段规则)->list:
        if not isinstance(值,(tuple,list)):
            raise 错误类(f'{字段名} 必须是元组')
        if 规则.最小长度 is not None and len(值)<规则.最小长度:
            raise 错误类(f'{字段名} 至少要有 {规则.最小长度} 项')
        if 规则.最大长度 is not None and len(值)>规则.最大长度:
            raise 错误类(f'{字段名} 至多只能有 {规则.最大长度} 项')
        if 自身.元素 is None:
            return list(值)
        元素规则=自身.元素规则(规则)
        结果=[]
        for 下标,项 in enumerate(值):
            结果.append(自身.元素.写出(项,f'{字段名}[{下标}]',错误类,元素规则))
        return 结果

class 任意json要求(要求):
    '任意 JSON 值字段：交出 JSON 往返后的分离副本'

    def 模式节点(自身)->dict:
        return {}

    def 检查(自身,值:object,字段名:str,错误类:type,规则:字段规则)->object:
        try:
            结果=快照json值(值)
        except ValueError:
            raise 错误类(f'{字段名} 必须是 JSON 值') from None
        return 自身.应用校验(结果,字段名,错误类,规则)

class 对象要求(要求):
    '嵌套对象字段：线上是对象，解析成另一个解析数据类的实例'
    def __init__(自身,数据类:type):
        自身.数据类=数据类

    def 模式节点(自身)->dict:
        return 解析数据类模式(自身.数据类)

    def 检查(自身,值:object,字段名:str,错误类:type,规则:字段规则)->object:
        if not isinstance(值,dict):
            raise 错误类(f'{字段名}（{值!r}）必须是对象')
        结果=自身.数据类.解析(值)
        return 自身.应用校验(结果,字段名,错误类,规则)

    def 检查已构造(自身,值:object,字段名:str,错误类:type,规则:字段规则)->object:
        if not isinstance(值,自身.数据类):
            raise 错误类(f'{字段名} 必须是 {自身.数据类.__name__}')
        return 自身.应用校验(值,字段名,错误类,规则)

    def 写出(自身,值:object,字段名:str,错误类:type,规则:字段规则)->dict:
        if not isinstance(值,自身.数据类):
            raise 错误类(f'{字段名} 必须是 {自身.数据类.__name__}')
        return 值.转字典()

class 可空要求(要求):
    '可空字段：值为 null 时通过，其余交给内层要求'
    def __init__(自身,内层:要求):
        自身.内层=内层

    def 模式节点(自身)->dict:
        return {'oneOf':[{'type':'null'},自身.内层.模式节点()]}

    def 检查规则(自身,规则:字段规则,归属:str):
        自身.内层.检查规则(规则,归属)

    def 检查(自身,值:object,字段名:str,错误类:type,规则:字段规则)->object:
        if 值 is None:
            return None
        return 自身.内层.检查(值,字段名,错误类,规则)

    def 检查已构造(自身,值:object,字段名:str,错误类:type,规则:字段规则)->object:
        if 值 is None:
            return None
        return 自身.内层.检查已构造(值,字段名,错误类,规则)

    def 写出(自身,值:object,字段名:str,错误类:type,规则:字段规则)->object:
        if 值 is None:
            return None
        return 自身.内层.写出(值,字段名,错误类,规则)

class 可缺席要求(要求):
    '可缺席字段：键不出现时属性是 缺席，出现时交给内层要求'
    def __init__(自身,内层:要求):
        自身.内层=内层

    def 模式节点(自身)->dict:
        return 自身.内层.模式节点()

    def 检查规则(自身,规则:字段规则,归属:str):
        自身.内层.检查规则(规则,归属)

    def 检查(自身,值:object,字段名:str,错误类:type,规则:字段规则)->object:
        '只有键出现才会走到这里，缺席由构造默认值落定'
        return 自身.内层.检查(值,字段名,错误类,规则)

    def 检查已构造(自身,值:object,字段名:str,错误类:type,规则:字段规则)->object:
        if 值 is 缺席:
            return 缺席
        return 自身.内层.检查已构造(值,字段名,错误类,规则)

    def 写出(自身,值:object,字段名:str,错误类:type,规则:字段规则)->object:
        '只有键出现才写出；缺席在 转字典 里已被跳过'
        return 自身.内层.写出(值,字段名,错误类,规则)

class 联合要求(要求):
    '判别联合：字符串变体按 线上值 选，数据类变体按固定字段选'

    def __init__(自身,成员:tuple,归属:str):
        '整理变体表并找出判别键'
        成员=tuple(成员)
        if len(成员)==0:
            raise TypeError(f'{归属} 的联合不能为空')
        for 变体 in 成员:
            if not isinstance(变体,type):
                raise TypeError(f'{归属} 的联合只能放类型')
        常量模式=all(not getattr(变体,'__解析数据类__',False) for 变体 in 成员)
        对象模式=all(getattr(变体,'__解析数据类__',False) for 变体 in 成员)
        if not 常量模式 and not 对象模式:
            raise TypeError(f'{归属} 不能混用数据类变体与字符串变体')
        自身.变体表={}
        自身.判别键=None
        if 常量模式:
            for 变体 in 成员:
                线上值=getattr(变体,'线上值',None)
                if not isinstance(线上值,str) or len(线上值)==0:
                    raise TypeError(f'{归属} 的 {变体.__name__} 缺少非空 线上值')
                if 线上值 in 自身.变体表:
                    raise TypeError(f'{归属} 的 线上值 {线上值} 重复')
                自身.变体表[线上值]=变体
            return
        for 变体 in 成员:
            声明表=getattr(变体,'__字段声明表__',())
            固定项=[声明 for 声明 in 声明表 if 声明.固定]
            if len(固定项)==0:
                raise TypeError(f'{归属} 的 {变体.__name__} 没有固定字段')
            键名=固定项[0].键名
            判别值=固定项[0].固定值
            if 自身.判别键 is None:
                自身.判别键=键名
            elif 键名!=自身.判别键:
                raise TypeError(f'{归属} 的变体必须共用同一个判别键')
            if 判别值 in 自身.变体表:
                raise TypeError(f'{归属} 的判别值 {判别值!r} 重复')
            自身.变体表[判别值]=变体

    def 可选值文本(自身)->str:
        '列出全部可接受的判别值'
        return '、'.join(str(判别值) for 判别值 in 自身.变体表)

    def 模式节点(自身)->dict:
        '常量联合给 enum；对象联合给判别键加各变体的属性并集'
        if 自身.判别键 is None:
            return {'enum':list(自身.变体表.keys())}
        属性={}
        必填=[自身.判别键]
        for 变体 in 自身.变体表.values():
            for 声明项 in getattr(变体,'__字段声明表__',()):
                if 声明项.固定:
                    属性[声明项.键名]={'const':声明项.固定值}
                else:
                    属性[声明项.键名]=声明项.要求.模式节点()
        return {'type':'object','properties':属性,'required':必填,'additionalProperties':False}

    def 检查(自身,值:object,字段名:str,错误类:type,规则:字段规则)->object:
        if 自身.判别键 is None:
            if not isinstance(值,str) or 值 not in 自身.变体表:
                raise 错误类(f'{字段名}（{值!r}）必须是{自身.可选值文本()}')
            return 自身.变体表[值]()
        if not isinstance(值,dict):
            raise 错误类(f'{字段名}（{值!r}）必须是对象')
        if 自身.判别键 not in 值:
            raise 错误类(f'{字段名} 缺少 {自身.判别键}')
        标签=值[自身.判别键]
        if not isinstance(标签,str) or 标签 not in 自身.变体表:
            raise 错误类(f'{字段名}.{自身.判别键}（{标签!r}）必须是{自身.可选值文本()}')
        return 自身.变体表[标签].解析(值)

    def 检查已构造(自身,值:object,字段名:str,错误类:type,规则:字段规则)->object:
        合法类型=tuple(自身.变体表.values())
        if type(值) not in 合法类型:
            raise 错误类(f'{字段名} 必须是{自身.可选值文本()}')
        return 值

    def 写出(自身,值:object,字段名:str,错误类:type,规则:字段规则)->object:
        for 判别值,变体 in 自身.变体表.items():
            if type(值) is 变体:
                if 自身.判别键 is None:
                    return 判别值
                return 值.转字典()
        raise 错误类(f'{字段名} 必须是{自身.可选值文本()}')

def 解析数据类模式(类:type)->dict:
    '解析数据类的模型可见模式：线上键名、可缺席字段与字段级枚举都照声明给出'
    属性={}
    必填=[]
    for 声明项 in getattr(类,'__字段声明表__',()):
        if 声明项.固定:
            属性[声明项.键名]={'const':声明项.固定值}
            continue
        属性[声明项.键名]=声明项.要求.模式节点()
        if not 声明项.有默认:
            必填.append(声明项.键名)
    节点={'type':'object','properties':属性,'additionalProperties':False}
    if len(必填)>0:
        节点['required']=必填
    return 节点

def 换算类型(原始:object,归属:str)->要求:
    '把字段注解换算成类型要求'
    if 原始 is 任意json:
        return 任意json要求()
    if 原始 is 未出现:
        raise TypeError(f'{归属} 不能只声明 未出现，要给出出现时的类型')
    if 原始 is str:
        return 文本要求()
    if 原始 is bool:
        return 布尔要求()
    if 原始 is int:
        return 整数要求()
    if 原始 is float:
        return 数字要求()
    if 原始 is tuple:
        return 元组要求()
    if 取来源(原始) is Literal:
        return 字面量要求(取参数(原始))
    来源=取来源(原始)
    if 来源 is tuple:
        参数=取参数(原始)
        if len(参数)==0:
            return 元组要求()
        if len(参数)==2 and 参数[1] is Ellipsis:
            return 元组要求(换算类型(参数[0],归属+' 的元素'))
        raise TypeError(f'{归属} 的元组类型只支持 tuple[元素, ...]')
    if 来源 is 联合 or isinstance(原始,联合类型):
        成员=取参数(原始)
        去缺席=tuple(项 for 项 in 成员 if 项 is not 未出现)
        其余=tuple(项 for 项 in 去缺席 if 项 is not 空类型)
        if len(其余)==0:
            raise TypeError(f'{归属} 的类型不能只有 None 或 未出现')
        可空=len(其余)<len(去缺席)
        可缺席=len(去缺席)<len(成员)
        if len(其余)==1:
            内层=换算类型(其余[0],归属)
        else:
            内层=联合要求(其余,归属)
        if 可空:
            内层=可空要求(内层)
        if 可缺席:
            return 可缺席要求(内层)
        return 内层
    if isinstance(原始,type) and getattr(原始,'__解析数据类__',False):
        return 对象要求(原始)
    raise TypeError(f'{归属} 的类型不支持：{原始!r}')

def 解析联合(类型联合:object,原始:object,错误类:type,字段名:str='值')->object:
    '按联合类型解析一份外部数据；用于类方法直接处理判别联合入口'
    要求=换算类型(类型联合,'联合')
    return 要求.检查(原始,字段名,错误类,字段规则())
