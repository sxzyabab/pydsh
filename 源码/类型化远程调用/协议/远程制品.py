'网关读取的协议面：远程方法的声明标记，以及严格编解码、调用描述符、远程贡献'
from __future__ import annotations
lazy import re
lazy from collections.abc import Callable as 可调用
lazy from dataclasses import dataclass as 数据类
lazy from typing import TYPE_CHECKING as 仅类型检查
lazy from ...依赖.cordis import 服务
lazy from .异常 import 协议消息错误
if 仅类型检查:
    from ...依赖.cordis import 上下文

__all__=[
    '远程标记工具','远程服务',
    '透传模式','描述符构造工具',
]

远程段模式=re.compile(r'^[A-Za-z0-9_$.-]+\Z',re.ASCII)
远程标记属性='_typert_remote_marker'
直接选项键=frozenset(('name','mode','resources'))
作用域选项键=frozenset(('name','resources'))

@数据类(frozen=True)
class 直接调用标记:
    '直接调用：端点解析到当前服务的同名方法'
    def 转字典(自身)->dict:
        '线路描述符上的 invocation'
        return {'kind':'direct'}

@数据类(frozen=True)
class 作用域调用标记:
    '从某一个远程作用域解析的调用。上下文键就是作用域键'
    上下文键:str

    def 转字典(自身)->dict:
        '线路描述符上的 invocation'
        return {'kind':'context','context':自身.上下文键}

@数据类(frozen=True)
class 远程标记选项:
    '装饰器选项里选出的三个声明字段。没给的字段留空，不补默认值'
    导出名:str|None=None
    模式:str|None=None
    资源:tuple|None=None

@数据类(frozen=True)
class 远程方法标记:
    '一个实例方法上的远程声明。类体执行时实例还不存在，标记先挂在函数上'
    调用:直接调用标记|作用域调用标记
    导出名:str|None=None
    模式:str|None=None
    资源:tuple|None=None

    def 转字典(自身,方法名:str)->dict:
        '网关读取的标记形状。导出名、流模式与读取器只在声明过时出现'
        结果={'method':方法名,'invocation':自身.调用.转字典()}
        if 自身.导出名 is not None:
            结果['exportName']=自身.导出名
        if 自身.模式 is not None:
            结果['mode']=自身.模式
        if 自身.资源 is not None:
            结果['resources']=dict(自身.资源)
        return 结果

class 远程标记工具:
    '在类体执行时把远程声明写到函数上，并在活实例上读回来'
    @staticmethod
    def 是否合法远程段(值:object)->bool:
        '端点段能否原样放进共享 RPC 载体。单独的 `.` 与 `..` 排除'
        return 值!='.' and 值!='..' and 远程段模式.match(值) is not None

    @staticmethod
    def 校验段名(主语:str,值:object):
        '非法端点段则抛。主语只出现在给人看的说明里'
        if not isinstance(值,str) or not 远程标记工具.是否合法远程段(值):
            raise 协议消息错误(f'{主语}只能包含端点段字符')

    @staticmethod
    def 收读取器(资源表:object)->tuple:
        '收齐种类到读取函数。空表或非函数当场拒绝'
        if not isinstance(资源表,dict) or len(资源表)==0:
            raise 协议消息错误('远程资源至少要有一个读取器')
        读取器=[]
        for 种类,读取 in 资源表.items():
            if not isinstance(种类,str) or not callable(读取):
                raise 协议消息错误(f'远程资源 "{种类}" 的读取器必须是函数')
            读取器.append((种类,读取))
        return tuple(读取器)

    @staticmethod
    def 解析选项(选项:dict,接受的键:object,说明:str)->远程标记选项:
        '按接受的键校验选项，取出导出名、流模式与资源读取器'
        if len(选项)==0 or any(键 not in 接受的键 for 键 in 选项):
            raise 协议消息错误(说明)
        if 'mode' in 选项 and 选项['mode']!='stream':
            raise 协议消息错误(说明)
        导出名=None
        if 'name' in 选项 and 选项['name'] is not None:
            远程标记工具.校验段名('远程导出名',选项['name'])
            导出名=选项['name']
        模式='stream' if 选项.get('mode')=='stream' else None
        资源=None
        if 'resources' in 选项 and 选项['resources'] is not None:
            资源=远程标记工具.收读取器(选项['resources'])
        return 远程标记选项(导出名,模式,资源)

    @staticmethod
    def 读取(方法:object)->远程方法标记|None:
        '方法上没有标记时为 None'
        return getattr(方法,远程标记属性,None)

    @staticmethod
    def 记下(方法:object,调用:直接调用标记|作用域调用标记,选项:远程标记选项):
        '同一份声明重复写不报错，字段不同则拒绝。字段都是值或同一份读取器表，按值比即可'
        导出名=None if 选项.导出名==方法.__name__ else 选项.导出名
        标记=远程方法标记(调用,导出名,选项.模式,选项.资源)
        现有标记=远程标记工具.读取(方法)
        if 现有标记 is not None:
            if 现有标记==标记:
                return
            raise 协议消息错误(f'远程方法 "{方法.__name__}" 的调用标记冲突')
        setattr(方法,远程标记属性,标记)

    @staticmethod
    def 装饰(调用:直接调用标记|作用域调用标记,选项:远程标记选项)->可调用:
        '返回把这一份调用标记写到方法上的装饰器'
        def 装饰器(方法:object)->object:
            远程标记工具.记下(方法,调用,选项)
            return 方法
        return 装饰器

    @staticmethod
    def 列出(服务实例:object)->list:
        '读取活实例上的远程标记。子类同名方法遮住基类，即使子类自己没有标记'
        结果=[]
        见过的名字=set()
        for 类 in type(服务实例).__mro__:
            for 名,成员 in 类.__dict__.items():
                if 名 in 见过的名字 or not callable(成员):
                    continue
                见过的名字.add(名)
                标记=远程标记工具.读取(成员)
                if 标记 is None:
                    continue
                结果.append(标记.转字典(名))
        return 结果

    @staticmethod
    def 远程(方法或选项:object=None)->可调用:
        '把公开实例方法标成直接远程调用。无参、字符串导出名，或 name、mode、resources 选项'
        if callable(方法或选项):
            return 远程标记工具.装饰(直接调用标记(),远程标记选项())(方法或选项)
        if isinstance(方法或选项,dict):
            说明='直接远程选项只能包含 name、mode 为 stream、resources'
            return 远程标记工具.装饰(直接调用标记(),远程标记工具.解析选项(方法或选项,直接选项键,说明))
        if 方法或选项 is not None:
            远程标记工具.校验段名('远程导出名',方法或选项)
            return 远程标记工具.装饰(直接调用标记(),远程标记选项(导出名=方法或选项))
        return 远程标记工具.装饰(直接调用标记(),远程标记选项())

    @staticmethod
    def 远程作用域(键:str,选项:object=None)->可调用:
        '为从某一个远程作用域解析的方法创建装饰器。第二参可以是导出名或 name、resources 选项'
        远程标记工具.校验段名('作用域键',键)
        调用=作用域调用标记(键)
        if isinstance(选项,dict):
            说明='作用域远程选项只能包含 name 或 resources'
            拆开选项=远程标记工具.解析选项(选项,作用域选项键,说明)
        elif isinstance(选项,str):
            远程标记工具.校验段名('远程导出名',选项)
            拆开选项=远程标记选项(导出名=选项)
        elif 选项 is not None:
            raise 协议消息错误('作用域远程的第二参只能是导出名或选项')
        else:
            拆开选项=远程标记选项()
        return 远程标记工具.装饰(调用,拆开选项)

    @staticmethod
    def 提供调用访问器(上下文:上下文):
        '同一棵上下文树只在根上登记一次 invocation 访问器'
        根=上下文.根
        if 'invocation' in 根.反射.属性表:
            return

        def 读取调用()->object:
            '调用外读 invocation 得到空；进行中由上下文自己的字段盖住'
            return None
        根.定义访问器('invocation',读取调用)

    @staticmethod
    def 绑定远程网关(服务实例:object,服务键:str,选项:dict|None=None)->dict:
        '把可见服务字段绑到 Cordis 键与线路命名空间。命名空间缺省等于服务键，空串不算缺省'
        if 选项 is None:
            选项={}
        远程标记工具.校验段名('服务键',服务键)
        if 'namespace' in 选项 and 选项['namespace'] is not None:
            命名空间=选项['namespace']
        else:
            命名空间=服务键
        远程标记工具.校验段名('命名空间',命名空间)
        上下文=服务实例.所属上下文
        if 上下文 is not None:
            远程标记工具.提供调用访问器(上下文)
        return {'service':服务实例,'serviceKey':服务键,'namespace':命名空间}

class 远程服务(服务):
    '经网关暴露注册名。typertRemote 供网关按名读取'
    def __init__(自身,上下文:上下文,服务键:str,选项:dict|None=None):
        '先以服务键登记，再用登记后的名称做网关绑定'
        super().__init__(上下文,服务键)
        if 选项 is None:
            选项={}
        自身.typertRemote=远程标记工具.绑定远程网关(自身,自身.名称,选项)

class 透传模式:
    '把线路值原样交回。结构是否合法由宿主方法边界负责'
    def parse(自身,值:object)->object:
        '原样返回'
        return 值

class 描述符构造工具:
    '拼三份线协议载荷。载荷键名就是线协议名，驼峰原样保留'
    @staticmethod
    def 严格编解码(类型符号:str,模式:object=None)->dict:
        'mode 为 strict。未给模式时用透传。create 交出这份模式'
        if 模式 is None:
            模式=透传模式()

        def 创建()->object:
            '交出已备好的模式'
            return 模式
        return {'mode':'strict','typeSymbol':类型符号,'schema':模式,'create':创建}

    @staticmethod
    def 调用描述符(
        标识:str,服务:object,命名空间:str,方法:str,参数列表:list,结果编解码:object,源码位置:object,
        实现:object=None,调用:object=None,作用域:object=None,取消:object=None,模式:object=None,上行:object=None,
    )->dict:
        '拼一条调用描述符。值为 None 的可选键不写入，以免和显式空值混成一类'
        if 调用 is None:
            调用={'kind':'direct'}
        描述符={
            'id':标识,
            'service':服务,
            'namespace':命名空间,
            'method':方法,
            'invocation':调用,
            'parameters':list(参数列表),
            'result':结果编解码,
            'sourceLocation':源码位置,
        }
        if 实现 is not None:
            描述符['implementation']=实现
        if 作用域 is not None:
            描述符['scope']=作用域
        if 取消 is not None:
            描述符['cancellation']=取消
        if 模式 is not None:
            描述符['mode']=模式
        if 上行 is not None:
            描述符['uplink']=上行
        return 描述符

    @staticmethod
    def 远程贡献(包名:str,描述符列表:list)->dict:
        'package 与 descriptors。描述符列表允许为空'
        return {'package':包名,'descriptors':list(描述符列表)}

