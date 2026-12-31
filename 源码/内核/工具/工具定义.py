'''工具定义与注册。工具就是一个普通 Python 函数：形参就是工具参数，注解就是类型。

工具函数的形参直接是业务参数，不接收任何参数字典。要拿执行上下文（会话、智能体、
调用号）时加一个名为 `执行` 的形参，它不进模型可见的参数表。

默认值表示参数可选；没有默认值就是必填。返回值按返回注解校验。
'''
from __future__ import annotations
lazy import dataclasses
lazy import inspect
lazy import json
lazy import typing
lazy from collections.abc import Callable as 可调用
lazy from ...工具.值 import 字段要求工具
lazy from .异常 import 工具参数错误

__all__=(
    '工具定义','类型检查器','模型参数投影','工具定义工具','执行形参','线上键','外部声明',
)

_空=inspect.Parameter.empty
_定义令牌=sentinel('_定义令牌')#只有装饰器持有，用来拒绝手工构造定义

执行形参='执行'#工具函数的保留形参，内核按名字注入执行上下文，不进模型可见参数
结果形参名=frozenset(('结果','结果值','值','工具结果','输出值'))#钩子里承接工具返回值的那个形参
参数形参名=frozenset(('参数','_参数'))#钩子里收整份参数字典的那个形参


@dataclasses.dataclass(frozen=True)
class 线上键:
    '形参名与线协议键名不同时，用它在注解里声明线上键名'
    名称:str


@dataclasses.dataclass(frozen=True)
class 外部声明:
    '''参数与输出不由函数签名描述的工具声明。

    模式由协议对端或调用方现算给出，校验也由声明自带，内核不解析函数签名。
    工具函数固定收 `(参数字典, 执行)` 两个位置参数。
    参数类型与输出类型只给 SDK 渲染用，缺省按 `dict` 渲染。
    '''
    参数模式:dict
    校验参数:可调用
    校验输出:可调用
    参数类型:object=None
    输出类型:object=None

    @classmethod
    def 从注解(类,参数记录:type,输出注解:object)->外部声明:
        '参数与输出都由 Python 注解描述时，按注解现算模式与校验'
        return 类(
            参数模式=模型参数投影._字面记录(参数记录),
            校验参数=lambda 值: 类型检查器.检查(参数记录,值,''),
            校验输出=lambda 值: 类型检查器.检查(输出注解,值,'value'),
            参数类型=参数记录,
            输出类型=输出注解,
        )


def _类型名按值(值:object)->str|None:
    '一个标量值对应的类型名；不是标量时给 None'
    if isinstance(值,bool):
        return 'boolean'
    if isinstance(值,int):
        return 'integer'
    if isinstance(值,float):
        return 'number'
    if isinstance(值,str):
        return 'string'
    if 值 is None:
        return 'null'
    return None


class 工具定义工具:
    '围绕工具定义构造、TypedDict 必填键与线上值解析的纯操作'

    @staticmethod
    def 必填键表(类:type,注解表:dict)->frozenset:
        '''TypedDict 的必填键。

        带 `from __future__ import annotations` 的模块里，TypedDict 建类时拿到的是字符串注解，
        它自己的 `__required_keys__` 因此看不见 `NotRequired`，会把所有键都算必填。
        这里按已求值的注解重算，`total=False` 的类则反过来以 `Required` 为必填。
        '''
        总计=getattr(类,'__total__',True)
        必填=set()
        for 键,注解 in 注解表.items():
            来源=typing.get_origin(注解)
            是可选=来源 is typing.NotRequired
            是必填=来源 is typing.Required
            if 是必填 or (总计 and not 是可选):
                必填.add(键)
        return frozenset(必填)

    @staticmethod
    def 解析值(注解:object,值:object)->object:
        '按注解把线上值转成序列或联合；标量原样'
        if 注解 is _空 or 注解 is None:
            return 值
        if typing.get_origin(注解) is typing.Annotated:
            return 工具定义工具.解析值(typing.get_args(注解)[0],值)
        来源=typing.get_origin(注解)
        if 来源 in (list,tuple):
            参数=typing.get_args(注解)
            if len(参数)>0 and isinstance(值,list):
                return 来源(工具定义工具.解析值(参数[0],项) for 项 in 值)
        #解析数据类自己带 解析 入口：线上字典在这里就变成实例，业务函数不必再拆字典
        if isinstance(注解,type) and getattr(注解,'__解析数据类__',False) and isinstance(值,dict):
            return 注解.解析(值)
        return 值

    @staticmethod
    def 构造定义(名称:str,描述:str,函数:可调用,**钩子:object)->工具定义:
        '构造一份定义。只供 注册工具 装饰器使用，其它调用点拿不到这个函数'
        return 工具定义(_定义令牌,名称,描述,函数,**钩子)

    @staticmethod
    def 构造外部定义(名称:str,描述:str,函数:可调用,外部:外部声明,**钩子:object)->工具定义:
        '''构造一份参数由外部模式描述的定义。

        函数固定收 `(参数字典, 执行)`；模式与校验都在声明里，内核不读函数签名。
        '''
        return 工具定义(_定义令牌,名称,描述,函数,外部=外部,**钩子)


class 类型检查器:
    '按 Python 注解检查一个值，交回违规说明'
    @staticmethod
    def 检查(注解:object,值:object,路径:str)->tuple:
        '一个注解与一个值的检查；路径是给模型的诊断位置'
        if 注解 is _空 or 注解 is None:
            return ()
        来源=typing.get_origin(注解)
        if 来源 is typing.Annotated:
            return 类型检查器.检查(typing.get_args(注解)[0],值,路径)
        if 注解 is type(None):
            return () if 值 is None else (f'"{路径}" 必须是 null',)
        标量={str:'字符串',int:'整数',float:'数字',bool:'布尔值'}.get(注解)
        if 标量 is not None:
            return 类型检查器._标量(注解,标量,值,路径)
        #Required 与 NotRequired 只是必填标记，检查按内层类型算
        if 来源 is typing.Required or 来源 is typing.NotRequired:
            参数=typing.get_args(注解)
            return () if len(参数)==0 else 类型检查器.检查(参数[0],值,路径)
        if 来源 is typing.Literal:
            return 类型检查器._字面量(typing.get_args(注解),值,路径)
        if 来源 in (list,set,tuple,frozenset):
            return 类型检查器._序列(来源,typing.get_args(注解),值,路径)
        if 来源 is dict:
            return 类型检查器._映射(typing.get_args(注解),值,路径)
        if 来源 is typing.Union:
            return 类型检查器._联合(typing.get_args(注解),值,路径)
        if isinstance(注解,type) and typing.is_typeddict(注解):
            return 类型检查器._字面记录(注解,值,路径)
        if isinstance(注解,type) and getattr(注解,'__解析数据类__',False):
            return 类型检查器._解析记录(注解,值,路径)
        return ()#不认识注解就当任意值，不拦

    @staticmethod
    def _标量(类型:type,文案:str,值:object,路径:str)->tuple:
        'bool 与 int 是不同种类，不互相顶替'
        if 类型 is bool:
            return () if isinstance(值,bool) else (f'"{路径}" 必须是{文案}',)
        if 类型 is int:
            if isinstance(值,bool) or not isinstance(值,int):
                return (f'"{路径}" 必须是{文案}',)
            return ()
        if 类型 is float:
            if isinstance(值,bool) or not isinstance(值,(int,float)):
                return (f'"{路径}" 必须是{文案}',)
            return ()
        return () if isinstance(值,类型) else (f'"{路径}" 必须是{文案}',)

    @staticmethod
    def _字面量(取值:tuple,值:object,路径:str)->tuple:
        '字面量只接受声明过的那几个值'
        if 值 in 取值:
            return ()
        允许=json.dumps(list(取值),ensure_ascii=False,separators=(',',':'))
        return (f'"{路径}" 必须是 {允许} 之一',)

    @staticmethod
    def _序列(来源:type,参数:tuple,值:object,路径:str)->tuple:
        '序列按元素类型逐项检查。线协议只发数组，tuple 注解也收 list'
        期望={list:list,tuple:tuple,set:set,frozenset:frozenset}[来源]
        if 来源 is tuple and isinstance(值,list):
            值=tuple(值)
        elif not isinstance(值,期望):
            return (f'"{路径}" 必须是{期望.__name__}',)
        if len(参数)==0:
            return ()
        违规=()
        for 下标,项 in enumerate(值):
            违规=违规+类型检查器.检查(参数[0],项,f'{路径}[{下标}]')
        return 违规

    @staticmethod
    def _映射(参数:tuple,值:object,路径:str)->tuple:
        '映射按键值类型检查每个值'
        if not isinstance(值,dict):
            return (f'"{路径}" 必须是对象',)
        if len(参数)<2:
            return ()
        违规=()
        for 键,项 in 值.items():
            违规=违规+类型检查器.检查(参数[1],项,f'{路径}.{键}')
        return 违规

    @staticmethod
    def _联合(分支:tuple,值:object,路径:str)->tuple:
        '任一分支通过即通过'
        for 项 in 分支:
            if len(类型检查器.检查(项,值,路径))==0:
                return ()
        return (f'"{路径}" 不符合任何允许的类型',)

    @staticmethod
    def _字面记录(类:type,值:object,路径:str)->tuple:
        'TypedDict 按声明的键检查，未声明的键拒绝'
        if not isinstance(值,dict):
            return (f'"{路径}" 必须是对象',)
        注解表=typing.get_type_hints(类,include_extras=True)
        必填键=工具定义工具.必填键表(类,注解表)
        违规=()
        for 键 in 必填键:
            if 键 not in 值:
                违规=违规+(f'缺少必填属性 "{路径}.{键}"',)
        for 键,项 in 值.items():
            if 键 not in 注解表:
                违规=违规+(f'"{路径}.{键}" 不是已声明的属性',)
                continue
            违规=违规+类型检查器.检查(注解表[键],项,f'{路径}.{键}')
        return 违规

    @staticmethod
    def _解析记录(类:type,值:object,路径:str)->tuple:
        '解析数据类按它自己的字段声明检查；值已经解析过时按实例类型放行'
        if isinstance(值,类):
            return ()
        if not isinstance(值,dict):
            return (f'"{路径}" 必须是对象',)
        try:
            类.解析(值)
        except Exception as 错误:
            return (f'"{路径}" 不合法：{错误}',)
        return ()


class 模型参数投影:
    '把注解投影成模型可见的参数表。这是线协议边界，内核内部不用它'
    @staticmethod
    def 拆元数据(注解:object)->tuple:
        '把 Annotated 拆成 (真类型, 描述, 线上键名)'
        描述=None
        键名=None
        if typing.get_origin(注解) is typing.Annotated:
            参数=typing.get_args(注解)
            注解=参数[0]
            for 元 in 参数[1:]:
                if isinstance(元,str):
                    描述=元
                elif isinstance(元,线上键):
                    键名=元.名称
        return 注解,描述,键名

    @staticmethod
    def 投影(注解:object)->dict:
        '一个注解投影成模型侧的参数描述'
        if 注解 is _空 or 注解 is None:
            return {}
        注解,描述,键名=模型参数投影.拆元数据(注解)
        if 注解 is _空 or 注解 is None:
            节点={}
        else:
            节点=模型参数投影._按类型(注解)
        if 描述 is not None:
            节点['description']=描述
        return 节点

    @staticmethod
    def _按类型(注解:object)->dict:
        '按类型本身给出模式节点'
        来源=typing.get_origin(注解)
        if 来源 is typing.Annotated:
            return 模型参数投影.投影(注解)
        if 注解 is type(None):
            return {'type':'null'}
        标量={str:'string',int:'integer',float:'number',bool:'boolean'}.get(注解)
        if 标量 is not None:
            return {'type':标量}
        if 来源 is typing.Required or 来源 is typing.NotRequired:
            参数=typing.get_args(注解)
            return {} if len(参数)==0 else 模型参数投影.投影(参数[0])
        if 来源 is typing.Literal:
            取值=list(dict.fromkeys(typing.get_args(注解)))
            return {'enum':取值}
        if 来源 in (list,set,tuple,frozenset):
            参数=typing.get_args(注解)
            return {'type':'array','items':{} if len(参数)==0 else 模型参数投影.投影(参数[0])}
        if 来源 is dict:
            参数=typing.get_args(注解)
            if len(参数)<2:
                return {'type':'object'}
            return {'type':'object','additionalProperties':模型参数投影.投影(参数[1])}
        if 来源 is typing.Union:
            return {'oneOf':[模型参数投影.投影(项) for 项 in typing.get_args(注解)]}
        if isinstance(注解,type) and typing.is_typeddict(注解):
            return 模型参数投影._字面记录(注解)
        if isinstance(注解,type) and getattr(注解,'__解析数据类__',False):
            return 模型参数投影._解析记录(注解)
        return {}

    @staticmethod
    def _字面记录(类:type)->dict:
        'TypedDict 投影成封闭对象'
        注解表=typing.get_type_hints(类,include_extras=True)
        属性={键:模型参数投影.投影(注解) for 键,注解 in 注解表.items()}
        必填键=工具定义工具.必填键表(类,注解表)
        节点={'type':'object','properties':属性,'additionalProperties':False}
        if len(必填键)>0:
            节点['required']=list(必填键)
        return 节点

    @staticmethod
    def _解析记录(类:type)->dict:
        '解析数据类投影成封闭对象，字段模式复用解析数据类自己的声明'
        return 字段要求工具.解析数据类模式(类)


class 函数签名:
    '一个工具函数的形参表：业务形参进参数表，执行上下文形参不进'
    def __init__(自身,函数:可调用):
        '按函数签名拆出业务形参与执行上下文形参'
        签名=inspect.signature(函数)
        自身.函数=函数
        自身.形参表=[]
        自身.接执行=执行形参 in 签名.parameters
        #只解析业务形参与返回注解。执行上下文形参既不进参数表也不进类型解析，
        #工具文件因此不必为它导入任何运行时类型
        待解析={}
        for 名,形参 in 签名.parameters.items():
            if 名==执行形参:
                continue
            if 形参.kind in (inspect.Parameter.VAR_POSITIONAL,inspect.Parameter.VAR_KEYWORD):
                continue
            待解析[名]=形参.annotation
            自身.形参表.append((名,形参.annotation,形参.default is _空))
        待解析['__return__']=签名.return_annotation
        解析后=函数签名._解析注解(待解析,函数)
        自身.形参表=[(名,解析后.get(名,注解),必填) for 名,注解,必填 in 自身.形参表]
        自身.返回注解=解析后.get('__return__',_空)

    def 线上名(自身,形参名:str)->str:
        '一个形参对应的线协议键名；没声明线上键就用形参名'
        for 名,注解,_必填 in 自身.形参表:
            if 名==形参名:
                _真类型,_描述,键名=模型参数投影.拆元数据(注解)
                return 形参名 if 键名 is None else 键名
        return 形参名

    def 形参按线上名(自身,线上键名:str)->str|None:
        '线协议键名反查形参名'
        for 名,注解,_必填 in 自身.形参表:
            _真类型,_描述,键名=模型参数投影.拆元数据(注解)
            实际名=形参名 if 键名 is None else 键名
            if 实际名==线上键名:
                return 名
        return None

    @staticmethod
    def _解析注解(注解表:dict,函数:可调用)->dict:
        '把可能是字符串的注解批量解析成真类型；解不开的原样留着'
        字符串项={名:注解 for 名,注解 in 注解表.items() if isinstance(注解,str)}
        if len(字符串项)==0:
            return 注解表
        命名空间=dict(getattr(函数,'__globals__',{}))
        命名空间.setdefault('__builtins__',__builtins__)
        结果=dict(注解表)
        for 名,注解 in 字符串项.items():
            try:
                结果[名]=eval(注解,命名空间)
            except Exception:
                pass
        return 结果

    def 参数模式(自身)->dict:
        '所有业务形参拼成一个封闭对象模式，键名用线上名'
        属性={}
        必填=[]
        for 名,注解,是必填 in 自身.形参表:
            键=自身.线上名(名)
            属性[键]=模型参数投影.投影(注解)
            if 是必填:
                必填.append(键)
        节点={'type':'object','properties':属性,'additionalProperties':False}
        if len(必填)>0:
            节点['required']=必填
        return 节点

    def 检查参数(自身,值:object)->tuple:
        '按形参表检查一次调用的参数字典'
        if not isinstance(值,dict):
            return ('工具参数必须是对象',)
        违规=()
        for 名,注解,必填 in 自身.形参表:
            键=自身.线上名(名)
            if 键 not in 值:
                if 必填:
                    违规=违规+(f'缺少必填参数 "{键}"',)
                continue
            真类型,_描述,_键名=模型参数投影.拆元数据(注解)
            违规=违规+类型检查器.检查(真类型,值[键],键)
        已声明={自身.线上名(名) for 名,_注解,_必填 in 自身.形参表}
        for 键 in 值:
            if 键 not in 已声明:
                违规=违规+(f'"{键}" 不是已声明的参数',)
        return 违规

    def 调用(自身,值:object,执行:object)->object:
        '把参数按注解解析成类型对象，再按形参名解包成关键字调用'
        关键字={}
        for 名,注解,必填 in 自身.形参表:
            键=自身.线上名(名)
            if 键 not in 值:
                continue
            真类型,_描述,_键名=模型参数投影.拆元数据(注解)
            关键字[名]=工具定义工具.解析值(真类型,值[键])
        if 自身.接执行:
            关键字[执行形参]=执行
        return 自身.函数(**关键字)

    def 解包(自身,值:object)->dict:
        '''把一次调用的参数字典按业务形参名解包成关键字。

        呈现钩子与业务形参一一对应，内核按形参名传参，钩子因此可以直接
        声明业务形参本身，不必收一个参数字典再自己取键。
        '''
        关键字={}
        for 名,注解,必填 in 自身.形参表:
            键=自身.线上名(名)
            if 键 not in 值:
                continue
            真类型,_描述,_键名=模型参数投影.拆元数据(注解)
            关键字[名]=工具定义工具.解析值(真类型,值[键])
        return 关键字


class 工具定义:
    '''一份工具定义：名称、描述、函数，以及若干可选的呈现钩子。

    参数与输出默认全部来自函数注解。参数由外部模式描述时，构造时交一份
    `外部声明`，内核不再解析函数签名，校验与模式都用声明里的那份。
    钩子都是可选的，不写就用默认行为。
    '''
    def __init__(自身,令牌:object,名称:str,描述:str,函数:可调用,渲染:可调用|None=None,
                 呈现调用:可调用|None=None,呈现结果:可调用|None=None,呈现元数据:可调用|None=None,
                 可并行:可调用|None=None,最长耗时:object=None,延后装载:bool=False,
                 投影内容:可调用|None=None,最终化内容:可调用|None=None,
                 外部:外部声明|None=None):
        '只允许装饰器调用：令牌不匹配就拒绝，防止手工构造定义'
        if 令牌 is not _定义令牌:
            raise 工具参数错误(['工具定义只能由 注册工具 装饰器产生，不允许手工构造'])
        if 外部 is not None and type(外部) is not 外部声明:
            raise 工具参数错误(['工具定义的外部声明必须是 外部声明'])
        自身.名称=名称
        自身._函数=函数
        自身._描述=描述
        自身._外部=外部
        自身._签名=None if 外部 is not None else 函数签名(函数)
        自身.渲染=渲染
        自身.呈现调用=呈现调用
        自身.呈现结果=呈现结果
        自身.呈现元数据=呈现元数据
        自身.可并行=可并行
        自身.最长耗时=最长耗时
        自身.延后装载=延后装载
        自身.投影内容=投影内容
        自身.最终化内容=最终化内容
        自身.拆除=None#登记后由登记口写入，供调用方注销

    @property
    def 描述(自身)->str:
        '模型可见描述。持有可调用时当场求值'
        if callable(自身._描述):
            return 自身._描述()
        return 自身._描述 or (自身._函数.__doc__ or '')

    @property
    def 参数模式(自身)->dict:
        '模型可见参数表：外部声明原样给出，否则按注解现算'
        if 自身._外部 is not None:
            return 自身._外部.参数模式
        return 自身._签名.参数模式()

    def 参数记录类型(自身)->type:
        '把业务形参合成一个 TypedDict 类型，供 SDK 声明渲染'
        if 自身._外部 is not None:
            return dict if 自身._外部.参数类型 is None else 自身._外部.参数类型
        字段表={}
        for 名,注解,_必填 in 自身._签名.形参表:
            字段表[名]=注解
        return typing.TypedDict(自身.名称+'Args',字段表)

    @property
    def 输出注解(自身)->object:
        '返回注解。外部声明给了输出类型就用它'
        if 自身._外部 is not None:
            return 自身._外部.输出类型
        return 自身._签名.返回注解

    def __call__(自身,*位置参数:object,**关键字参数:object)->object:
        '调用注册的真函数，按普通 Python 函数的方式传参'
        return 自身._函数(*位置参数,**关键字参数)

    def 参数违规(自身,值:object)->tuple:
        '一次调用的参数违规说明。外部声明走它自带的校验'
        if 自身._外部 is not None:
            return tuple(自身._外部.校验参数(值))
        return 自身._签名.检查参数(值)

    def 调用(自身,执行:object)->object:
        '按一次调用的参数执行。参数不合声明时抛 工具参数错误'
        违规=自身.参数违规(执行.参数)
        if len(违规)>0:
            raise 工具参数错误(list(违规))
        if 自身._外部 is not None:
            return 自身._函数(执行.参数,执行)
        return 自身._签名.调用(执行.参数,执行)

    def 检查输出(自身,值:object)->tuple:
        '检查一次成功返回值'
        if 自身._外部 is not None:
            return tuple(自身._外部.校验输出(值))
        return 类型检查器.检查(自身._签名.返回注解,值,'value')

    def 渲染结果(自身,执行:object,值:object)->list:
        '模型可见内容块。给了渲染器就用它，否则字符串原样、其余按紧凑 JSON'
        if 自身.渲染 is not None:
            return 自身._调钩子(自身.渲染,执行.参数,值)
        if isinstance(值,str):
            return [{'type':'text','text':值}]
        return [{'type':'text','text':json.dumps(自身.物化输出(值),ensure_ascii=False,separators=(',',':'))}]

    def 物化输出(自身,值:object)->object:
        '把返回值写成线协议值：有 转字典 就转，否则原样'
        if hasattr(值,'转字典'):
            return 值.转字典()
        if isinstance(值,list):
            return [项.转字典() if hasattr(项,'转字典') else 项 for 项 in 值]
        return 值

    def 判断可并行(自身,参数:object)->bool:
        '没有分类器、参数不合声明或分类器抛错，都按独占处理'
        if 自身.可并行 is None:
            return False
        if len(自身.参数违规(参数))>0:
            return False
        try:
            return 自身.可并行(**自身._钩子参数(自身.可并行,参数)) is True
        except Exception:
            return False

    def 呈现待处理(自身,参数:object)->object|None:
        '待处理卡片；没有呈现器或参数不合声明时给 None'
        if 自身.呈现调用 is None:
            return None
        if len(自身.参数违规(参数))>0:
            return None
        return 自身.呈现调用(**自身._钩子参数(自身.呈现调用,参数))

    def 呈现已完成(自身,参数:object,结果:object)->object|None:
        '已完成卡片；没有呈现器或参数不合声明时给 None'
        if 自身.呈现结果 is None:
            return None
        if len(自身.参数违规(参数))>0:
            return None
        return 自身._调钩子(自身.呈现结果,参数,结果)

    def 渲染元数据(自身,执行:object,值:object)->object|None:
        '呈现元数据；没有投影器时给 None'
        if 自身.呈现元数据 is None:
            return None
        return 自身._调钩子(自身.呈现元数据,执行.参数,值)

    def _解包参数(自身,参数:object)->dict:
        '把参数字典按业务形参名解包，供钩子按真实形参名接收'
        if 自身._外部 is not None or not isinstance(参数,dict):
            return {}
        return 自身._签名.解包(参数)

    def _钩子参数(自身,钩子:可调用,参数:object)->dict:
        '''只交出钩子自己声明了的形参，其余不传。缺席的可选形参走钩子自己的默认值。

        钩子用下划线前缀标自己不用某个业务形参时（`_路径`、`_网址`），照样按去掉前缀
        的名字对齐，否则那个形参拿不到值、又没默认值，调用会缺参。
        外部声明的形参表在协议对端，内核解析不出业务形参名，钩子改用 `参数` 收整份字典。
        '''
        可用=自身._解包参数(参数)
        声明=inspect.signature(钩子).parameters
        关键字={}
        for 名 in 声明:
            候选=名.lstrip('_')
            if 候选 in 可用:
                关键字[名]=可用[候选]
            elif 名 in 参数形参名 and isinstance(参数,dict):
                关键字[名]=参数
        return 关键字

    def _调钩子(自身,钩子:可调用,参数:object,结果:object)->object:
        '''按钩子自己声明的形参名调它。

        业务形参按名对齐；结果交给钩子里那个按约定命名的形参。业务形参里可选的
        那几个在调用里可能缺席，不能拿「第一个没填的」当结果形参，否则结果会被
        塞进可选业务形参，真正的结果形参反而缺参。
        '''
        关键字=自身._钩子参数(钩子,参数)
        声明=inspect.signature(钩子).parameters
        缺=[名 for 名 in 声明 if 名 not in 关键字 and 名!=执行形参]
        接结果=[名 for 名 in 缺 if 名 in 结果形参名]
        if len(接结果)>0:
            关键字[接结果[0]]=结果
        elif len(缺)>0:
            关键字[缺[len(缺)-1]]=结果#没按约定命名时取最后一个，前面的留给钩子自己的默认值
        return 钩子(**关键字)

    def __repr__(自身)->str:
        return f'工具定义({自身.名称!r})'
