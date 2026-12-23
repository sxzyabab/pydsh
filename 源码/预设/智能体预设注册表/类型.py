'智能体预设注册表的取值形态：声明、名册、组合清单与作用域绑定'
from __future__ import annotations
from dataclasses import dataclass as 数据类
from .挂载 import 预设挂载
from .异常 import 预设注册表错误

__all__=[
    '预设声明','注册表配置','智能体预设信息','预设名册行','预设名册','预设文档',
    '声明行','挂载行','活动模块','预设组合','组合检查',
    '世代','定义','作用域绑定','预设排序键',
]


@数据类(frozen=True)
class 预设声明:
    '一条预设的身份、展示字段与子插件列表。插件行是加载器配置，保持原列表'
    标识:str
    插件列表:list
    名称:str|None=None
    说明:str|None=None
    次序:object=None

    @classmethod
    def 从原始(类,数据:object)->预设声明:
        '从声明字典读出预设。插件行不在这里拆'
        if type(数据) is not dict:
            raise 预设注册表错误('预设声明必须是对象')
        if 'id' not in 数据 or not isinstance(数据['id'],str):
            raise 预设注册表错误('预设声明需要标识')
        if 'plugins' not in 数据:
            raise 预设注册表错误('预设声明需要插件列表')
        名称=数据['name'] if 'name' in 数据 else None
        说明=数据['description'] if 'description' in 数据 else None
        次序=数据['order'] if 'order' in 数据 else None
        return 类(数据['id'],数据['plugins'],名称,说明,次序)


@数据类(frozen=True)
class 注册表配置:
    '部署默认与用户选定默认'
    默认:str|None=None
    选定默认:str|None=None

    @classmethod
    def 从原始(类,数据:object)->注册表配置:
        '从注册表配置字典读出两项默认'
        if 数据 is None:
            return 类()
        if type(数据) is not dict:
            raise 预设注册表错误('注册表配置必须是对象')
        默认=数据['default'] if 'default' in 数据 else None
        选定=数据['selectedDefault'] if 'selectedDefault' in 数据 else None
        return 类(默认,选定)


@数据类(frozen=True)
class 智能体预设信息:
    '一条声明的当前元数据。缺席的展示字段用空值'
    标识:str
    名称:str=''
    说明:str=''
    次序:object=None
    损坏说明:object=None


@数据类(frozen=True)
class 预设名册行:
    '远程名册里的一行，带是否默认'
    标识:str
    是默认:bool
    名称:str|None=None
    说明:str|None=None
    次序:object=None
    损坏说明:object=None

    def 转字典(自身)->dict:
        '写成名册线路字典。缺席的展示字段省略'
        结果={'id':自身.标识,'isDefault':自身.是默认}
        if 自身.名称 is not None:
            结果['name']=自身.名称
        if 自身.说明 is not None:
            结果['description']=自身.说明
        if 自身.次序 is not None:
            结果['order']=自身.次序
        if 自身.损坏说明 is not None:
            结果['broken']=自身.损坏说明
        return 结果


@数据类(frozen=True)
class 预设名册:
    '当前部署提供的名册'
    预设:tuple

    def 转字典(自身)->dict:
        '写成名册线路字典'
        return {'presets':[一行.转字典() for 一行 in 自身.预设]}


@数据类(frozen=True)
class 预设文档:
    '一份预设声明写成的只读文本'
    智能体预设:str
    内容:str
    名称:str|None=None
    说明:str|None=None

    def 转字典(自身)->dict:
        '写成文档线路字典'
        结果={'agentPreset':自身.智能体预设,'content':自身.内容}
        if 自身.名称 is not None:
            结果['name']=自身.名称
        if 自身.说明 is not None:
            结果['description']=自身.说明
        return 结果


@数据类(frozen=True)
class 声明行:
    '激活前展平的一行。条件没写时不进字典'
    编号:object
    模块名:str
    启用:object
    条件:object=None

    def 转字典(自身)->dict:
        '写成清单线路字典'
        结果={'entryId':自身.编号,'moduleName':自身.模块名,'enabled':自身.启用}
        if 自身.条件 is not None:
            结果['condition']=自身.条件
        return 结果


@数据类(frozen=True)
class 挂载行:
    '已挂载树的一行。条件和纤程状态没写时不进字典'
    编号:object
    模块名:str
    启用:object
    条件:object=None
    纤程状态:object=None

    def 转字典(自身)->dict:
        '写成清单线路字典'
        结果={'entryId':自身.编号,'moduleName':自身.模块名,'enabled':自身.启用}
        if 自身.条件 is not None:
            结果['condition']=自身.条件
        if 自身.纤程状态 is not None:
            结果['fiberState']=自身.纤程状态
        return 结果


@数据类(frozen=True)
class 活动模块:
    '仍在运行的模块。基准没写时不进字典'
    模块名:str
    用宿主基准:bool
    基准:object=None

    def 转字典(自身)->dict:
        '写成检查线路字典'
        结果={'moduleName':自身.模块名,'useHostBase':自身.用宿主基准}
        if 自身.基准 is not None:
            结果['baseUrl']=自身.基准
        return 结果


@数据类(frozen=True)
class 预设组合:
    '一份声明的名册身份与插件行'
    标识:str
    是默认:bool
    行:tuple
    名称:str|None=None
    说明:str|None=None
    损坏说明:object=None


@数据类(frozen=True)
class 组合检查:
    '一份仍持留修订的活动模块与泄漏服务'
    标识:str
    模块:tuple
    泄漏服务:tuple


@数据类(eq=False)
class 世代:
    '一份已激活的修订，以及有多少人在用它'
    作用域:object
    作用域键:object
    挂载:预设挂载
    用户数:int=0
    已退役:bool=False


@数据类(eq=False)
class 定义:
    '一条声明。激活失败时 损坏 有说明，世代 为空'
    配置:预设声明
    上下文:object
    世代:object=None
    损坏:object=None


@数据类(eq=False)
class 作用域绑定:
    '一个作用域键接到哪一份修订，以及可改接它的句柄'
    父绑定句柄:object
    世代:世代


def 预设排序键(预设项:object)->tuple:
    '次序缺席排到最后，同次序按标识'
    次序=float('inf') if 预设项.次序 is None else 预设项.次序
    return (次序,预设项.标识)
