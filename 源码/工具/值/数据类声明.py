'解析数据类的字段声明、构造与线上键转换'
from __future__ import annotations
lazy import sys
lazy from collections.abc import Callable as 可调用
lazy from annotationlib import get_annotations as 获取注解
lazy from dataclasses import (
    MISSING as 缺失默认值,
    Field as 字段对象,
    dataclass as 数据类,
    field as 数据字段,
)
lazy from .字段要求 import 字段规则,字段要求工具,可缺席要求,缺席

__all__=['字段','解析数据类']

@数据类(frozen=True)
class 字段配置:
    '字段行上的元数据：线上键名与约束规则'
    键名:object=None
    规则:字段规则=字段规则()

@数据类(frozen=True)
class 字段声明:
    '解析数据类里一条字段的完整声明：属性名、线上键名、类型要求、规则与默认值'
    属性名:str
    键名:str
    要求:object
    规则:字段规则
    有默认:bool
    默认值:object
    固定:bool
    固定值:object

def 字段(*,键名:str|None=None,默认值:object=缺失默认值,最小值:object=None,最大值:object=None,正数:bool=False,
        最小长度:object=None,最大长度:object=None,首尾无空白:bool=False,校验:可调用|None=None,固定为:object=缺失默认值,
        元素最小值:object=None,元素最大值:object=None,元素正数:bool=False,元素最小长度:object=None,
        元素最大长度:object=None,元素首尾无空白:bool=False)->字段对象:
    '声明线上字段：键名对应 JSON 键，默认值表示可缺席，固定为表示判别常量'
    if 固定为 is not 缺失默认值 and 默认值 is not 缺失默认值:
        raise TypeError('字段不能同时声明固定值与默认值')
    规则=字段规则(
        最小值=最小值,
        最大值=最大值,
        正数=正数,
        最小长度=最小长度,
        最大长度=最大长度,
        首尾无空白=首尾无空白,
        校验=校验,
        元素最小值=元素最小值,
        元素最大值=元素最大值,
        元素正数=元素正数,
        元素最小长度=元素最小长度,
        元素最大长度=元素最大长度,
        元素首尾无空白=元素首尾无空白,
    )
    元数据={'解析字段':字段配置(键名=键名,规则=规则)}
    if 固定为 is not 缺失默认值:
        元数据['固定为']=固定为
        return 数据字段(default=固定为,init=False,metadata=元数据)
    if 默认值 is 缺失默认值:
        return 数据字段(metadata=元数据)
    return 数据字段(default=默认值,metadata=元数据)

def 解析数据类(*,错误:type,相等:bool=True,容忍未知键:bool=False)->可调用:
    '''把字段要求声明在类体里的普通类变成冻结数据类，并生成解析与写出；相等为假时按对象同一性认。

    容忍未知键用于解析外部对端给的载荷：多出来的键被丢掉而不是报错。请求侧保持严格。'''
    def 装饰(目标类:type)->type:
        '收集字段声明、转成数据类并挂上转换入口'
        继承声明=[]
        已见属性=set()
        for 基类 in reversed(目标类.__mro__[1:]):
            基表=getattr(基类,'__字段声明表__',())
            for 声明项 in 基表:
                if 声明项.属性名 not in 已见属性:
                    继承声明.append(声明项)
                    已见属性.add(声明项.属性名)
        求值局部={}
        for 名,值 in vars(目标类).items():
            if not isinstance(值,字段对象):
                求值局部[名]=值
        原始注解=获取注解(
            目标类,
            globals=sys.modules[目标类.__module__].__dict__,
            locals=求值局部,
            eval_str=True,
        )#future 导入后注解是字符串；类命名空间里字段名已绑成 Field，不能拿来求值
        自有声明=[]
        已用键名=set(声明项.键名 for 声明项 in 继承声明)
        for 属性名,原始类型 in 原始注解.items():
            归属=f'{目标类.__name__}.{属性名}'
            要求=字段要求工具.换算类型(原始类型,归属)
            键名=属性名
            有默认=False
            默认值=None
            固定=False
            固定值=None
            规则=字段规则()
            属性值=目标类.__dict__.get(属性名,缺失默认值)
            if 属性值 is not 缺失默认值:
                if (not isinstance(属性值,字段对象)) or ('解析字段' not in 属性值.metadata):
                    raise TypeError(f'{归属} 必须用 字段(...) 声明')
                配置=属性值.metadata['解析字段']
                if 配置.键名 is not None:
                    键名=配置.键名
                规则=配置.规则
                if '固定为' in 属性值.metadata:
                    固定=True
                    固定值=属性值.metadata['固定为']
                elif 属性值.default is not 缺失默认值:
                    有默认=True
                    默认值=属性值.default
                elif 属性值.default_factory is not 缺失默认值:
                    raise TypeError(f'{归属} 不支持 default_factory')
            if isinstance(要求,可缺席要求):
                #缺席由注解里的 未出现 给出，落点只能是哨兵，不能再有内容默认值
                if 固定 or 有默认:
                    raise TypeError(f'{归属} 声明了 未出现，不能再给默认值或固定为')
                if 属性值 is 缺失默认值:
                    属性值=数据字段(metadata={'解析字段':字段配置()},kw_only=True)
                    setattr(目标类,属性名,属性值)
                属性值.default=缺席
                属性值.kw_only=True
                有默认=True
                默认值=缺席
            if 键名 in 已用键名:
                raise TypeError(f'{目标类.__name__} 的键名 {键名} 重复')
            要求.检查规则(规则,归属)
            已用键名.add(键名)
            声明项=字段声明(
                属性名=属性名,
                键名=键名,
                要求=要求,
                规则=规则,
                有默认=有默认,
                默认值=默认值,
                固定=固定,
                固定值=固定值,
            )
            自有声明.append(声明项)
        全部声明=tuple(继承声明)+tuple(自有声明)
        已见默认=False
        for 声明项 in 全部声明:
            #dataclass 只允许无默认字段排在默认字段之前，越界的这些字段补仅关键字
            if 声明项.固定:
                continue
            if 声明项.有默认:
                已见默认=True
                continue
            if not 已见默认:
                continue
            字段项=目标类.__dict__.get(声明项.属性名)
            if 字段项 is None:
                字段项=数据字段(metadata={'解析字段':字段配置()},kw_only=True)
                setattr(目标类,声明项.属性名,字段项)
            elif 字段项.kw_only is not True:#未声明时是 MISSING 哨兵，不能用真值判断
                字段项.kw_only=True
        原后处理=目标类.__dict__.get('__post_init__')
        继承后处理=None
        if 原后处理 is None:
            for 基类 in 目标类.__mro__[1:]:
                if '__post_init__' in 基类.__dict__:
                    继承后处理=基类.__dict__['__post_init__']
                    break

        def 字段后处理(自身):
            '构造后检查字段并运行类自己写的跨字段检查'
            for 声明项 in 全部声明:
                字段值=getattr(自身,声明项.属性名)
                新值=声明项.要求.检查已构造(字段值,声明项.键名,错误,声明项.规则)
                if 新值 is not 字段值:
                    object.__setattr__(自身,声明项.属性名,新值)
            if 原后处理 is not None:
                原后处理(自身)
            elif 继承后处理 is not None:
                继承后处理(自身)

        目标类.__post_init__=字段后处理
        转换后=数据类(frozen=True,eq=相等)(目标类)
        转换后.__解析数据类__=True
        转换后.__字段声明表__=全部声明

        if '解析' not in 目标类.__dict__:
            def 解析(类自身,原始:object)->object:
                '从线上字典解析并校验成实例，未知键和非法字段都抛出 错误'
                if not isinstance(原始,dict):
                    raise 错误('需要对象')
                if not 容忍未知键:
                    for 键 in 原始:
                        if 键 not in 已用键名:
                            raise 错误(f'未知键 "{键}"')
                参数={}
                for 声明项 in 全部声明:
                    if 声明项.固定:
                        if 声明项.键名 not in 原始:
                            raise 错误(f'缺少必填字段 {声明项.键名}')
                        检查值=声明项.要求.检查(原始[声明项.键名],声明项.键名,错误,声明项.规则)
                        if 检查值!=声明项.固定值 or type(检查值) is not type(声明项.固定值):
                            raise 错误(f'{声明项.键名}（{原始[声明项.键名]!r}）必须是 {声明项.固定值!r}')
                        continue
                    if 声明项.键名 in 原始:
                        参数[声明项.属性名]=声明项.要求.检查(原始[声明项.键名],声明项.键名,错误,声明项.规则)
                    elif not 声明项.有默认:
                        raise 错误(f'缺少必填字段 {声明项.键名}')
                return 类自身(**参数)
            转换后.解析=classmethod(解析)

        if '转字典' not in 目标类.__dict__:
            def 转字典(自身)->dict:
                '按声明的线上键写出字典；等于声明默认值的可缺字段不写'
                结果={}
                for 声明项 in 全部声明:
                    if 声明项.固定:
                        结果[声明项.键名]=声明项.要求.写出(声明项.固定值,声明项.键名,错误,声明项.规则)
                        continue
                    值=getattr(自身,声明项.属性名)
                    if 声明项.有默认 and 值==声明项.默认值:
                        continue
                    结果[声明项.键名]=声明项.要求.写出(值,声明项.键名,错误,声明项.规则)
                return 结果
            转换后.转字典=转字典
        return 转换后
    return 装饰
