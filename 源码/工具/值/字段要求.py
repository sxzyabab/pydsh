'字段类型要求：把线上 JSON 值检查成 Python 值，写出时反向转换。类型由字段注解给出，约束由字段行给出'
from __future__ import annotations
lazy from collections.abc import Callable as 可调用
lazy from dataclasses import dataclass as 数据类
lazy from math import isfinite as 是有限数
lazy from types import NoneType as 空类型,UnionType as 联合类型
lazy from typing import Union as 联合,get_args as 取参数,get_origin as 取来源,Literal
lazy from .json值 import json值工具
lazy from ...基础设施.通用工具.数值工具 import 是否整值数

class 任意json:
    '任意 JSON 值标记类型。Python 没有对应的内置类型'
    __slots__=()

class 未出现:
    '键在载荷里没有出现。null 是值，这个不是'
    __slots__=()

    def __repr__(自身)->str:
        return '缺席'

缺席=未出现()#可缺席字段的默认值，判断一律用 is


class 数值:
    '有限数值标记类型：收整数或浮点并保留原类型。Python 的 int 与 float 是两个类型'
    __slots__=()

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

class 字段问题:
    '一条校验失败。路径是字段段序列，消息说明这一条为什么失败'
    路径:tuple
    消息:str

    def 转字典(自身)->dict:
        '线路形状：path 与 message'
        return {'path':list(自身.路径),'message':自身.消息}

class 收集错误(Exception):
    '多问题收集模式的失败。问题按字段路径逐条列出，不中断在第一条'

    def __init__(自身,问题:tuple):
        '记下问题表'
        super().__init__('; '.join('.'+'.'.join(str(段) for 段 in 项.路径)+': '+项.消息 for 项 in 问题) if len(问题)>0 else '校验失败')
        自身.问题=问题

class 收集器:
    '''多问题收集。逐字段检查，问题全部收下而不是中断在第一条。

    用法：进入 收集 上下文，失败记录在 问题 上，退出时如果有问题就抛 收集错误。'''

    def __init__(自身):
        '建空问题表'
        自身.问题=[]

    def __enter__(自身)->收集器:
        '进入收集'
        return 自身

    def __exit__(自身,异常类型:object,异常:object,回溯:object)->bool:
        '退出时有问题就抛收集错误，否则放行'
        if 异常 is not None:
            return False
        if len(自身.问题)>0:
            raise 收集错误(tuple(自身.问题))
        return False

    def 收(自身,字段名:str,检查:可调用)->object:
        '跑一次检查，失败记录在 字段名 上并交回 None'
        try:
            return 检查()
        except Exception as 错误:
            自身.问题.append(字段问题((字段名,),str(错误)))
            return None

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

class 数值要求(要求):
    '有限数值字段：收整数或浮点，拒绝布尔，保留原类型不转浮点'
    支持约束=frozenset(('最小值','最大值','正数'))

    def 模式节点(自身)->dict:
        return {'type':'number'}

    def 检查(自身,值:object,字段名:str,错误类:type,规则:字段规则)->object:
        if isinstance(值,bool) or not isinstance(值,(int,float)):
            raise 错误类(f'{字段名}（{值!r}）必须是有限数值')
        if isinstance(值,float) and not 是有限数(值):
            raise 错误类(f'{字段名}（{值!r}）必须是有限数值')
        if 规则.正数 and 值<=0:
            raise 错误类(f'{字段名}（{值!r}）必须是正数')
        if 规则.最小值 is not None and 值<规则.最小值:
            raise 错误类(f'{字段名}（{值!r}）必须不小于 {规则.最小值}')
        if 规则.最大值 is not None and 值>规则.最大值:
            raise 错误类(f'{字段名}（{值!r}）必须不大于 {规则.最大值}')
        return 自身.应用校验(值,字段名,错误类,规则)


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

    def __init__(自身,元素:object=None):
        '''记下元素类型要求；缺席时不检查元素。

        元素是一个要求时逐个套用；是一个元组时按位置套用，长度必须恰好相等。'''
        if isinstance(元素,tuple):
            自身.元素=None
            自身.定长元素=元素
        else:
            自身.元素=元素
            自身.定长元素=None

    def 模式节点(自身)->dict:
        if 自身.定长元素 is not None:
            return {'type':'array','items':{'oneOf':[项.模式节点() for 项 in 自身.定长元素]}}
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
        if 自身.定长元素 is not None:
            for 下标,要求 in enumerate(自身.定长元素):
                要求.检查规则(字段规则(),f'{归属} 的第 {下标} 项')
            return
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
        if 自身.定长元素 is not None:
            if len(值)!=len(自身.定长元素):
                raise 错误类(f'{字段名} 必须恰好有 {len(自身.定长元素)} 项')
            结果=[]
            for 下标,项 in enumerate(值):
                要求=自身.定长元素[下标]
                子名=f'{字段名}[{下标}]'
                if 已构造:
                    结果.append(要求.检查已构造(项,子名,错误类,字段规则()))
                else:
                    结果.append(要求.检查(项,子名,错误类,字段规则()))
            return tuple(结果)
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
        if 自身.定长元素 is not None:
            if len(值)!=len(自身.定长元素):
                raise 错误类(f'{字段名} 必须恰好有 {len(自身.定长元素)} 项')
            return [自身.定长元素[下标].写出(项,f'{字段名}[{下标}]',错误类,字段规则()) for 下标,项 in enumerate(值)]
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
            结果=json值工具.快照json值(值)
        except ValueError:
            raise 错误类(f'{字段名} 必须是 JSON 值') from None
        return 自身.应用校验(结果,字段名,错误类,规则)

class 字典要求(要求):
    '裸字典字段：线上是对象，交出键为字符串的副本；给了值类型就逐值检查'

    def __init__(自身,值要求:object=None):
        '记下值类型要求；缺席时只查键'
        自身.值要求=值要求

    def 模式节点(自身)->dict:
        if 自身.值要求 is None:
            return {'type':'object'}
        return {'type':'object','additionalProperties':自身.值要求.模式节点()}

    def 检查(自身,值:object,字段名:str,错误类:type,规则:字段规则)->dict:
        if not isinstance(值,dict):
            raise 错误类(f'{字段名}（{值!r}）必须是对象')
        结果={}
        for 键,项 in 值.items():
            if not isinstance(键,str):
                raise 错误类(f'{字段名} 的键必须是字符串')
            if 自身.值要求 is None:
                结果[键]=项
            else:
                结果[键]=自身.值要求.检查(项,f'{字段名}.{键}',错误类,字段规则())
        return 自身.应用校验(结果,字段名,错误类,规则)

    def 写出(自身,值:object,字段名:str,错误类:type,规则:字段规则)->dict:
        if not isinstance(值,dict):
            raise 错误类(f'{字段名} 必须是对象')
        if 自身.值要求 is None:
            return dict(值)
        return {键:自身.值要求.写出(项,f'{字段名}.{键}',错误类,字段规则()) for 键,项 in 值.items()}


class 对象要求(要求):
    '嵌套对象字段：线上是对象，解析成另一个解析数据类的实例'
    def __init__(自身,数据类:type):
        自身.数据类=数据类

    def 模式节点(自身)->dict:
        return 字段要求工具.解析数据类模式(自身.数据类)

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
    '''联合：字符串变体按 线上值 选，数据类变体有共同判别键时按它选，否则逐支尝试。

    判别模式用于同一个键下取值决定变体的场合（方法名、事件类型）；逐支尝试用于
    靠字段组合区分、没有判别键的场合（同一操作的不同参数形状）。'''

    def __init__(自身,成员:tuple,归属:str):
        '整理变体表并找出判别键；没有共同判别键时改为逐支尝试'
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
        自身.成员=成员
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
        #对象变体：每个都有固定字段且共用同一个键才走判别，否则逐支尝试
        判别键=None
        判别表={}
        可判别=True
        for 变体 in 成员:
            固定项=[声明 for 声明 in getattr(变体,'__字段声明表__',()) if 声明.固定]
            if len(固定项)==0:
                可判别=False
                break
            键名=固定项[0].键名
            if 判别键 is None:
                判别键=键名
            elif 键名!=判别键:
                可判别=False
                break
            判别值=固定项[0].固定值
            if 判别值 in 判别表:
                raise TypeError(f'{归属} 的判别值 {判别值!r} 重复')
            判别表[判别值]=变体
        if 可判别:
            自身.判别键=判别键
            自身.变体表=判别表

    def 可选值文本(自身)->str:
        '列出全部可接受的判别值'
        return '、'.join(str(判别值) for 判别值 in 自身.变体表)

    def 模式节点(自身)->dict:
        '常量联合给 enum；对象联合给 oneOf，每支是它自己的封闭对象模式'
        if 自身.判别键 is None and len(自身.变体表)>0:
            return {'enum':list(自身.变体表.keys())}
        return {'oneOf':[字段要求工具.解析数据类模式(变体) for 变体 in 自身.成员]}

    def 检查(自身,值:object,字段名:str,错误类:type,规则:字段规则)->object:
        if 自身.判别键 is None and len(自身.变体表)==0:
            return 自身.逐支(值,字段名,错误类)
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
        try:
            return 自身.变体表[标签].解析(值)
        except 错误类 as 错误:
            raise 错误类(f'{字段名}.{错误}') from None

    def 逐支(自身,值:object,字段名:str,错误类:type)->object:
        '没有判别键时按声明顺序逐支尝试，第一支通过即采用'
        问题=[]
        for 变体 in 自身.成员:
            try:
                return 变体.解析(值)
            except 错误类 as 错误:
                问题.append(str(错误))
        raise 错误类(f'{字段名}（{值!r}）不符合任何一支：'+' 或 '.join(问题))

    def 检查已构造(自身,值:object,字段名:str,错误类:type,规则:字段规则)->object:
        合法类型=tuple(自身.变体表.values()) if len(自身.变体表)>0 else 自身.成员
        if type(值) not in 合法类型:
            raise 错误类(f'{字段名} 必须是{自身.可选值文本() or "声明过的变体"}')
        return 值

    def 写出(自身,值:object,字段名:str,错误类:type,规则:字段规则)->object:
        for 判别值,变体 in 自身.变体表.items():
            if type(值) is 变体:
                if 自身.判别键 is None:
                    return 判别值
                return 值.转字典()
        for 变体 in 自身.成员:
            if type(值) is 变体:
                return 值.转字典()
        raise 错误类(f'{字段名} 必须是{自身.可选值文本() or "声明过的变体"}')

class 字段要求工具:
    '把字段注解换成类型要求，并提供通用字段校验'

    @staticmethod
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

    @staticmethod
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
        if 原始 is 数值:
            return 数值要求()
        if 原始 is tuple:
            return 元组要求()
        if 原始 is dict:
            return 字典要求()
        if 取来源(原始) is dict:
            参数=取参数(原始)
            if len(参数)<2:
                return 字典要求()
            return 字典要求(字段要求工具.换算类型(参数[1],归属+' 的值'))
        if 取来源(原始) is Literal:
            return 字面量要求(取参数(原始))
        来源=取来源(原始)
        if 来源 is tuple:
            参数=取参数(原始)
            if len(参数)==0:
                return 元组要求()
            if len(参数)==2 and 参数[1] is Ellipsis:
                return 元组要求(字段要求工具.换算类型(参数[0],归属+' 的元素'))
            return 元组要求(tuple(字段要求工具.换算类型(项,归属+' 的元素') for 项 in 参数))
        if 来源 is 联合 or isinstance(原始,联合类型):
            成员=取参数(原始)
            去缺席=tuple(项 for 项 in 成员 if 项 is not 未出现)
            其余=tuple(项 for 项 in 去缺席 if 项 is not 空类型)
            if len(其余)==0:
                raise TypeError(f'{归属} 的类型不能只有 None 或 未出现')
            可空=len(其余)<len(去缺席)
            可缺席=len(去缺席)<len(成员)
            if len(其余)==1:
                内层=字段要求工具.换算类型(其余[0],归属)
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

    @staticmethod
    def 解析联合(类型联合:object,原始:object,错误类:type,字段名:str='值')->object:
        '按联合类型解析一份外部数据；用于类方法直接处理判别联合入口'
        要求=字段要求工具.换算类型(类型联合,'联合')
        return 要求.检查(原始,字段名,错误类,字段规则())

    @staticmethod
    def 是整值数(值:object)->int:
        '整数或数值为整数的浮点，排除布尔；交出 int'
        if not 是否整值数(值):
            raise ValueError('必须是整数')
        return int(值)

    @staticmethod
    def 是非负整数(值:object)->int:
        '非负整数，排除布尔'
        整数=字段要求工具.是整值数(值)
        if 整数<0:
            raise ValueError('必须是非负整数')
        return 整数

    @staticmethod
    def 是正整数(值:object)->int:
        '正整数，排除布尔'
        整数=字段要求工具.是整值数(值)
        if 整数<=0:
            raise ValueError('必须是正整数')
        return 整数

    @staticmethod
    def 是标识(值:object)->object:
        '去空白后 1 到 80 字'
        if not isinstance(值,str):
            raise ValueError('标识必须是字符串')
        文本=值.strip()
        if len(文本)<1 or len(文本)>80:
            raise ValueError('标识长度必须在 1 到 80')
        return 文本

    @staticmethod
    def 是笔记标识(值:object)->object:
        '新笔记是 uuid，旧日志里还有 note- 加 16 位十六进制'
        if isinstance(值,str) and len(值)==21 and 值.startswith('note-') and all(字 in '0123456789abcdef' for 字 in 值[5:]):
            return 值
        if not isinstance(值,str):
            raise ValueError('笔记标识必须是字符串')
        from uuid import UUID as 唯一标识
        try:
            唯一标识(值)
        except ValueError:
            raise ValueError('笔记标识必须是 uuid') from None
        return 值

    @staticmethod
    def 是时间戳(值:object)->object:
        '墙钟毫秒。拒绝布尔、NaN 与无穷'
        if isinstance(值,bool) or not isinstance(值,(int,float)):
            raise ValueError('时间戳必须是数')
        if isinstance(值,float) and not 是有限数(值):
            raise ValueError('时间戳必须是有限数')
        if 值<0:
            raise ValueError('时间戳不能为负')
        return 值

    @staticmethod
    def 是完成度(值:object)->object:
        '完成单位和总单位。总单位必须大于 0'
        if not isinstance(值,(list,tuple)) or len(值)!=2:
            raise ValueError('完成度必须是两个数')
        已完成=值[0]
        总数=值[1]
        if isinstance(已完成,bool) or not isinstance(已完成,(int,float)) or 已完成<0:
            raise ValueError('完成单位必须是非负数')
        if isinstance(总数,bool) or not isinstance(总数,(int,float)) or 总数<=0:
            raise ValueError('总单位必须是正数')
        return (已完成,总数)

    @staticmethod
    def 是句子表(值:object)->object:
        '一行一句，每句 1 到 600 字'
        if not isinstance(值,list):
            raise ValueError('句子表必须是数组')
        结果=[]
        for 项 in 值:
            if not isinstance(项,str):
                raise ValueError('句子必须是字符串')
            文本=项.strip()
            if len(文本)<1 or len(文本)>600:
                raise ValueError('句子长度必须在 1 到 600')
            结果.append(文本)
        return tuple(结果)

    @staticmethod
    def 是去空白文本(下限:int,上限:int)->可调用:
        '去掉两端空白后长度落在闭区间，交出空白已去掉的文本'
        def 校验(值:object)->object:
            if not isinstance(值,str):
                raise ValueError('必须是字符串')
            文本=值.strip()
            if len(文本)<下限 or len(文本)>上限:
                raise ValueError(f'去掉空白后长度必须在 {下限} 到 {上限}')
            return 文本
        return 校验

    @staticmethod
    def 是枚举(允许:tuple)->可调用:
        '只收列出的值'
        def 校验(值:object)->object:
            if 值 not in 允许:
                raise ValueError('必须是 '+'、'.join(str(项) for 项 in 允许)+' 之一')
            return 值
        return 校验

def 是有限数值(值:object)->object:
    '整数或有限浮点，排除布尔；保留原类型'
    if isinstance(值,bool) or not isinstance(值,(int,float)):
        raise ValueError('必须是数')
    if isinstance(值,float) and not 是有限数(值):
        raise ValueError('必须是有限数')
    return 值

def 是标记(期望:object)->可调用:
    '只收这一个值，类型也必须一致'
    def 校验(值:object)->object:
        if type(值) is not type(期望) or 值!=期望:
            raise ValueError(f'必须是 {期望!r}')
        return 值
    return 校验

def 是可选标记(期望:object)->可调用:
    '空或这一个值'
    def 校验(值:object)->object:
        if 值 is None:
            return None
        if type(值) is not type(期望) or 值!=期望:
            raise ValueError(f'必须是 null 或 {期望!r}')
        return 值
    return 校验

