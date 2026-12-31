'''把工具的参数与输出注解渲染成 PTC 的 Python SDK 声明，并拼出 tools:sdk 提示词段。

渲染的输入是工具定义本身，不是任何模式字典：参数注解与返回注解直接转成 typing
表达式。渲染过程中生成的辅助类型名归渲染器持有。
'''
from __future__ import annotations
lazy import typing
lazy import unicodedata
lazy from dataclasses import dataclass as 数据类
lazy from dataclasses import replace as 替换
lazy from .工具定义 import 工具定义,工具定义工具

__all__=('python类型渲染器',)

保留字={
    'False','None','True','and','as','assert','async','await','break','class',
    'continue','def','del','elif','else','except','finally','for','from','global',
    'if','import','in','is','lambda','nonlocal','not','or','pass','raise',
    'return','try','while','with','yield','__debug__',
}#硬关键字之外，__debug__ 也不可作名
导入顺序=('Any','Literal','NotRequired','Protocol','TypedDict')


class 类型渲染状态:
    '一次渲染收集的已占用类名与 typing 导入。渲染期间可变'
    def __init__(自身):
        '建空登记簿'
        自身.类声明=[]
        自身.已用类名=set()
        自身.下一类号={}
        自身.类型符号=set()


class python类型渲染器:
    '把注解渲染成 Python typing 类型表达式'
    def __init__(自身):
        '建空登记簿'
        自身.状态=类型渲染状态()

    @staticmethod
    def 是否裸标识符(名称:str)->bool:
        '名字能否作为裸 Python 标识符发出'
        return 名称.isidentifier() and unicodedata.normalize('NFKC',名称)==名称

    @staticmethod
    def 缩进前缀(层数:int)->str:
        '一层缩进的行前缀（每层四空格）'
        return '    '*层数

    @staticmethod
    def 是否可作字段(名称:str)->bool:
        '字段名能否作为类语法 TypedDict 字段'
        if not python类型渲染器.是否裸标识符(名称) or 名称 in 保留字:
            return False
        return not (名称.startswith('__') and not 名称.endswith('__'))

    def 分配类名(自身,基名:str)->str:
        '预约一个唯一类名，碰撞时加数字后缀'
        名称=基名
        if 名称 in 自身.状态.已用类名:
            序号=自身.状态.下一类号.get(基名,2)
            while f'{基名}{序号}' in 自身.状态.已用类名:
                序号+=1
            名称=f'{基名}{序号}'
            自身.状态.下一类号[基名]=序号+1
        自身.状态.已用类名.add(名称)
        return 名称

    def 渲染(自身,注解:object,类名:str)->str:
        '把一个注解渲染成 typing 表达式；不认识的注解给 Any'
        if 注解 is None:
            return 'Any'
        来源=typing.get_origin(注解)
        if 来源 is typing.Annotated:
            return 自身.渲染(typing.get_args(注解)[0],类名)
        if 注解 is type(None):
            return 'None'
        标量={str:'str',int:'int',float:'float',bool:'bool'}.get(注解)
        if 标量 is not None:
            return 标量
        if 来源 is typing.Required or 来源 is typing.NotRequired:
            参数=typing.get_args(注解)
            if len(参数)==0:
                return 'Any'
            内层=自身.渲染(参数[0],类名)
            if 来源 is typing.NotRequired:
                自身.状态.类型符号.add('NotRequired')
                return 'NotRequired['+内层+']'
            return 内层
        if 来源 is typing.Literal:
            自身.状态.类型符号.add('Literal')
            return 'Literal['+', '.join(自身._字面量文本(项) for 项 in typing.get_args(注解))+']'
        if 来源 in (list,set,tuple,frozenset):
            参数=typing.get_args(注解)
            元素='Any' if len(参数)==0 else 自身.渲染(参数[0],类名+'Item')
            return {list:'list',set:'set',tuple:'tuple',frozenset:'frozenset'}[来源]+'['+元素+']'
        if 来源 is dict:
            参数=typing.get_args(注解)
            if len(参数)<2:
                自身.状态.类型符号.add('Any')
                return 'dict[str, Any]'
            return 'dict[str, '+自身.渲染(参数[1],类名+'Value')+']'
        if 来源 is typing.Union:
            return ' | '.join(自身.渲染(项,类名) for 项 in typing.get_args(注解))
        if isinstance(注解,type) and typing.is_typeddict(注解):
            return 自身._字面记录(注解,类名)
        if isinstance(注解,type):
            return 注解.__name__
        自身.状态.类型符号.add('Any')
        return 'Any'

    @staticmethod
    def _字面量文本(值:object)->str:
        '标量字面量的 Python 写法'
        if 值 is True:
            return 'True'
        if 值 is False:
            return 'False'
        if 值 is None:
            return 'None'
        if isinstance(值,str):
            return repr(值)
        return str(值)

    def _字面记录(自身,类:type,类名:str)->str:
        'TypedDict 渲染成类声明，返回类名'
        名称=自身.分配类名(类名 or 类.__name__)
        注解表=typing.get_type_hints(类,include_extras=True)
        必填键=工具定义工具.必填键表(类,注解表)
        自身.状态.类型符号.add('TypedDict')
        行列表=['class '+名称+'(TypedDict):']
        for 键,注解 in 注解表.items():
            if not 自身.是否可作字段(键):
                行列表.append(自身.缩进前缀(1)+'# '+键+' 不能作类字段，见注释')
                continue
            类型文本=自身.渲染(注解,名称+键[0].upper()+键[1:])
            if 键 in 必填键:
                行列表.append(自身.缩进前缀(1)+键+': '+类型文本)
            else:
                自身.状态.类型符号.add('NotRequired')
                行列表.append(自身.缩进前缀(1)+键+': NotRequired['+类型文本+']')
        if len(行列表)==1:
            行列表.append(自身.缩进前缀(1)+'pass')
        自身.状态.类声明.append('\n'.join(行列表))
        return 名称

    @staticmethod
    def 渲染工具sdkpy(工具列表:list)->str:
        '渲染完整 tools:sdk 提示词段（Python 风味）'
        return sdk段落工具.渲染(工具列表)


sdk说明='''## 为 run_code 编写代码

`run_code` 需要两个必填参数：`description`，对程序做什么的简短摘要，以及 `code` —— 一个异步 Python 函数的函数体（顶层 `await` 和 `return` 都可用）。运行时恰好绑定下面声明的两个名字：`tools` 和 `ToolCallError`。其余全部是描述参数与返回类型的静态桩 —— 尤其是 `TypedDict` 类在运行时并不存在，所以用普通 `dict`/`list` JSON 值构造参数：`await tools.name({"field": 1})`，绝不要 `FooArgs(field=1)`，那会抛出 `NameError`。在程序内部：

- 以 `await tools.name(args)` 调用工具 —— 怪异、保留或以下划线开头的名字用下标访问：`await tools["my-tool"](args)`。每次调用都解析为该工具的带类型规范 JSON 值（见下面每个方法的返回类型）。工具参数必须是无损 JSON。
- 失败的工具调用抛出 `ToolCallError`，其 `toolName` 标识失败的工具，其消息可供人阅读 —— 用 `try/except` 包住以处理并继续。
- 相互独立的只读调用可以在 `asyncio.gather` 下重叠（安全调用并发运行；会修改的调用单独运行，按提交顺序）。有依赖的工作用 `await` 串起来。
- 用 `print(...)` 和/或顶层 `return <value>` 给出本次运行的答案；返回值必须是无损 JSON。只有你打印和返回的内容才是程序输出。含图片的成功工具结果会在运行后附上，以便你在下一步查看；其余中间结果不进入对话，所以只提取你需要的部分。

可用工具：'''


class sdk段落工具:
    '把工具定义列表拼成 Python 风味的 tools:sdk 提示词段落'
    @staticmethod
    def 渲染(工具列表:list)->str:
        '渲染完整 tools:sdk 提示词段（Python 风味）'
        已排序=sorted(工具列表,key=lambda 定义:定义.名称)
        渲染器=python类型渲染器()
        渲染器.状态.类型符号.add('Protocol')
        成员=[]
        语句数=0
        for 定义 in 已排序:
            参数类型=渲染器.渲染(定义.参数记录类型(),定义.名称+'Args')
            输出类型=渲染器.渲染(定义.输出注解,定义.名称+'Output')
            名称=定义.名称
            if python类型渲染器.是否裸标识符(名称) and 名称 not in 保留字 and not 名称.startswith('_'):
                成员.append(python类型渲染器.缩进前缀(1)+'async def '+名称+'(self, args: '+参数类型+') -> '+输出类型+': ...')
                语句数+=1
            else:
                成员.append(python类型渲染器.缩进前缀(1)+'# tools['+repr(名称)+'](args: '+参数类型+') -> '+输出类型)
        if 语句数>0:
            体行=成员
        else:
            体行=[python类型渲染器.缩进前缀(1)+'pass']+成员
        体='\n'.join(体行)
        导入=[符号 for 符号 in 导入顺序 if 符号 in 渲染器.状态.类型符号]
        if len(渲染器.状态.类声明)>0:
            类块='\n\n'.join(渲染器.状态.类声明)+'\n\n'
        else:
            类块=''
        错误声明='class ToolCallError(Exception):\n    toolName: str'
        声明='from typing import '+', '.join(导入)+'\n\n'+错误声明+'\n\n'+类块+'class Tools(Protocol):\n'+体+'\n\ntools: Tools'
        return sdk说明+'\n\n```python\n'+声明+'\n```'
