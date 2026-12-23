'''把已强制的 JSON Schema 渲染成 Python typing 类型表达式，并拼出 tools:sdk 提示词段。

模式节点是线协议白名单里的任意 JSON，仍按原键读；渲染帧是不可变值，
已占用类名与 typing 符号是渲染期间的可变登记簿，归渲染器持有。
'''
from __future__ import annotations
import re
import unicodedata
from dataclasses import dataclass as 数据类
from dataclasses import replace as 替换
from .json模式 import 模式校验工具
from .异常 import python类型渲染错误 as 类型渲染错误

__all__=('python类型渲染器',)

保留字={
    'False','None','True','and','as','assert','async','await','break','class',
    'continue','def','del','elif','else','except','finally','for','from','global',
    'if','import','in','is','lambda','nonlocal','not','or','pass','raise',
    'return','try','while','with','yield','__debug__',
}#硬关键字之外，__debug__ 也不可作名
导入顺序=('Any','Literal','NotRequired','Protocol','TypedDict')
不可打印=re.compile(r'[\u0000-\u0008\u000e-\u001f\u007f-\u009f]')#Unicode Cc 控制符
未配对代理=re.compile(r'[\ud800-\udfff]')
类名基上限=120
列表嵌套上限=180

@数据类(frozen=True)
class 渲染子:
    '渲染帧要下钻的模式、类名前缀与 list 深度'
    模式:object
    类名:str
    列表深度:int

@数据类(frozen=True)
class 渲染帧:
    '一帧 Python 类型渲染。子节点、子类型与条目都是元组，改写时整帧替换'
    模式:object
    类名:str
    阶段:str
    种类:object=None
    节点:object=None
    列表深度:int=0
    子节点列表:tuple=()
    子下标:int=0
    子类型:tuple=()
    条目:tuple=()
    已分配:object=None


class 类型渲染状态:
    '一次渲染收集的类声明、已占用类名、碰撞计数与 typing 导入。渲染期间可变'
    def __init__(自身,类声明:list|None=None,已用类名:set|None=None,下一类号:dict|None=None,类型符号:set|None=None):
        '建渲染登记簿；缺省为空表'
        自身.类声明=[] if 类声明 is None else 类声明
        自身.已用类名=set() if 已用类名 is None else 已用类名
        自身.下一类号={} if 下一类号 is None else 下一类号
        自身.类型符号=set() if 类型符号 is None else 类型符号


class python类型渲染器:
    '把已断言的模式渲染成 Python typing 类型表达式'
    @staticmethod
    def 是否裸标识符(名称:str)->bool:
        '名字能否作为裸 Python 标识符发出'
        return 名称.isidentifier() and unicodedata.normalize('NFKC',名称)==名称#NFKC 后仍须与原文相同

    @staticmethod
    def 缩进前缀(层数:int)->str:
        'indent 层行前缀（每层四空格）'
        return '    '*层数

    @staticmethod
    def 转义不可打印(字符:str)->str:
        'Cc 控制转成 \\xNN'
        return '\\x'+format(ord(字符),'02x')

    @staticmethod
    def 转义代理(字符:str)->str:
        '未配对代理转成 \\uNNNN'
        return '\\u'+format(ord(字符),'04x')

    @classmethod
    def 折叠描述(类,模式节点:dict)->str|None:
        '模式节点折叠成单行的 description'
        描述=模式节点['description'] if 'description' in 模式节点 else None
        if not isinstance(描述,str):
            return None
        折叠=re.sub(r'\s+',' ',描述,count=0,flags=re.ASCII)
        折叠=不可打印.sub(类.转义不可打印,折叠)
        折叠=未配对代理.sub(类.转义代理,折叠)
        折叠=折叠.strip()
        return None if len(折叠)==0 else 折叠

    @classmethod
    def 文档行(类,描述:object,层数:int)->list:
        '工具 description 的单行文档字符串；没有则无行'
        折叠=类.折叠描述({'description':描述})
        if 折叠 is None:
            return []
        转义=折叠.replace('\\','\\\\').replace('"','\\"')#先反斜杠，避免二次转义引号
        return [类.缩进前缀(层数)+'"""'+转义+'"""']

    @staticmethod
    def 是否续写(字符:str)->bool:
        '字符能否出现在标识符续写位置'
        return ('x'+字符).isidentifier()#前置 x 才能测续写位

    @classmethod
    def 驼峰(类,原始:str)->str:
        '把名字 CamelCase 成 Python 类型标识符'
        段列表=[]
        当前=[]
        for 字符 in 原始:
            if 字符=='_' or not 类.是否续写(字符):
                if 当前:
                    段列表.append(''.join(当前))
                    当前=[]
                continue
            当前.append(字符)
        if 当前:
            段列表.append(''.join(当前))
        拼接=''
        for 段 in 段列表:
            if len(段)==0:
                continue
            拼接+=段[0].upper()+段[1:]
        拼接=unicodedata.normalize('NFKC',拼接)
        if 拼接 and 拼接[0].isidentifier() and not 拼接[0].isdigit():
            结果=拼接
        else:
            结果='Tool'+拼接#非法标识符头时加 Tool
        return unicodedata.normalize('NFKC',结果)

    @staticmethod
    def 截断类名基(基名:str)->str:
        '把类名基截到上限'
        if len(基名)<=类名基上限:
            return 基名
        截断=基名[:类名基上限]
        if 截断 and 0xD800<=ord(截断[-1])<=0xDBFF:
            return 截断[:-1]#丢掉被切开的高代理
        return 截断

    @classmethod
    def 分配类名(类,基名:str,状态:类型渲染状态)->str:
        '从基名预约唯一类名，碰撞时加后缀'
        截断=类.截断类名基(基名)
        名称=截断
        if 名称 in 状态.已用类名:
            序号=状态.下一类号.get(截断,2)
            while f'{截断}{序号}' in 状态.已用类名:
                序号+=1
            名称=f'{截断}{序号}'
            状态.下一类号[截断]=序号+1
        状态.已用类名.add(名称)
        return 名称

    @classmethod
    def 子类名基(类,基名:str,片段:str)->str:
        '把子名片段接到父类名基上'
        return 类.截断类名基(unicodedata.normalize('NFKC',基名+片段))

    @staticmethod
    def python标量(值:object)->str:
        '把已校验标量渲染成 Python 字面量文本'
        if 值 is True:
            return 'True'
        if 值 is False:
            return 'False'
        if isinstance(值,str):
            return 模式校验工具.转json(值)
        if 值 is None:
            return 'None'#null 标量到不了渲染，留给模式边界
        return str(值)

    @classmethod
    def 渲染受约束标量(类,节点:dict,宽类型:str,状态:类型渲染状态)->str:
        '把已校验标量 const/enum 渲染成 Literal，否则回落宽类型'
        if 'const' in 节点:
            状态.类型符号.add('Literal')
            return 'Literal['+类.python标量(节点['const'])+']'
        if 'enum' in 节点:
            状态.类型符号.add('Literal')
            return 'Literal['+', '.join(类.python标量(项) for 项 in 节点['enum'])+']'
        return 宽类型

    @classmethod
    def 是否可作typeddict字段(类,名称:str)->bool:
        '字段名能否作为类语法 TypedDict 字段'
        if not 类.是否裸标识符(名称):
            return False
        if 名称 in 保留字:
            return False
        if 名称.startswith('__') and not 名称.endswith('__'):
            return False#双下划线开头会被名字修饰
        return True

    def __init__(自身):
        '建空帧表、空根结果与默认登记簿'
        自身.状态=类型渲染状态()
        自身.帧表=[]
        自身.根结果=None

    def 渲染类型(自身,模式节点:object,类名:str,状态:类型渲染状态)->str:
        '映射类型；不受支持或畸形模式降为 Any'
        自身.状态=状态
        try:
            return 自身._渲染类型实现(模式节点,类名)
        except Exception:
            状态.类型符号.add('Any')
            return 'Any'

    def _渲染类型实现(自身,模式节点:object,类名:str)->str:
        '把一个 JSON Schema 节点映射成 Python 类型表达式'
        模式校验工具.断言受支持(模式节点)
        自身.帧表=[渲染帧(模式=模式节点,类名=类名,阶段='start')]
        自身.根结果=None
        while len(自身.帧表)>0:
            帧=自身.帧表[-1]
            if 帧.阶段=='children':
                自身._走子阶段(帧)
            else:
                自身._走起始阶段(帧)
        if 自身.根结果 is None:
            return 'Any'
        return 自身.根结果

    def _改帧(自身,**关键字参数:object)->渲染帧:
        '冻结帧不能改字段，写回栈顶后下一轮才读得到'
        新帧=替换(自身.帧表[-1],**关键字参数)
        自身.帧表[-1]=新帧
        return 新帧

    def _结束(自身,类型文本:str):
        '完成当前帧，把类型文本交给父帧'
        自身.帧表.pop()
        if len(自身.帧表)==0:
            自身.根结果=类型文本
            return
        父=自身.帧表[-1]
        自身.帧表[-1]=替换(父,子类型=父.子类型+(类型文本,))

    def _走子阶段(自身,帧:渲染帧):
        '子阶段把 oneOf、数组和 TypedDict 收成类型文本'
        if 帧.子下标<len(帧.子节点列表):
            子=帧.子节点列表[帧.子下标]
            if 子 is None:
                raise 类型渲染错误('缺少 Python 渲染子节点')
            自身._改帧(子下标=帧.子下标+1)
            自身.帧表.append(渲染帧(模式=子.模式,类名=子.类名,阶段='start',列表深度=子.列表深度))
            return
        if 帧.种类=='oneOf':
            自身._结束(' | '.join(帧.子类型))
        elif 帧.种类=='array':
            元素=帧.子类型[0] if len(帧.子类型)>0 else 'Any'
            自身._结束('list['+元素+']')
        else:
            自身._收TypedDict(帧)

    def _收TypedDict(自身,帧:渲染帧):
        '把已渲染的字段类型拼成一个 TypedDict 类声明'
        节点=帧.节点
        名称=帧.已分配
        if 节点 is None or 名称 is None:
            raise 类型渲染错误('缺少 TypedDict 帧状态')
        必填=set(节点['required'] if 'required' in 节点 else ())
        行列表=['class '+名称+'(TypedDict):']
        下标=0
        while 下标<len(帧.条目):
            条目=帧.条目[下标]
            字段类型=帧.子类型[下标] if 下标<len(帧.子类型) else None
            if 条目 is None or 字段类型 is None:
                raise 类型渲染错误('缺少 TypedDict 字段类型')
            字段,字段模式=条目
            描述=python类型渲染器.折叠描述(字段模式)
            if 描述 is not None:
                行列表.append(python类型渲染器.缩进前缀(1)+'# '+描述)
            if 字段 in 必填:
                行列表.append(python类型渲染器.缩进前缀(1)+字段+': '+字段类型)
            else:
                自身.状态.类型符号.add('NotRequired')
                行列表.append(python类型渲染器.缩进前缀(1)+字段+': NotRequired['+字段类型+']')
            下标+=1
        if 'additionalProperties' not in 节点 or 节点['additionalProperties'] is not False:
            行列表.append(python类型渲染器.缩进前缀(1)+'# Additional keys beyond those declared are allowed.')
        if len(行列表)==1:
            行列表.append(python类型渲染器.缩进前缀(1)+'pass')
        自身.状态.类声明.append('\n'.join(行列表))
        自身._结束(名称)

    def _走起始阶段(自身,帧:渲染帧):
        '起始阶段按 oneOf 或 type 压子帧；空类名不能具名'
        自身._改帧(阶段='children')
        节点=帧.模式
        if 'oneOf' in 节点:
            子列表=tuple(
                渲染子(支,python类型渲染器.子类名基(帧.类名,str(支下标+1)),帧.列表深度)
                for 支下标,支 in enumerate(节点['oneOf'])
            )
            自身._改帧(种类='oneOf',子节点列表=子列表)
            return
        if 'type' not in 节点:
            自身.状态.类型符号.add('Any')
            自身._结束('Any')
            return
        类型名=节点['type']
        if 类型名=='string':
            自身._结束(python类型渲染器.渲染受约束标量(节点,'str',自身.状态))
        elif 类型名=='number':
            自身._结束(python类型渲染器.渲染受约束标量(节点,'float',自身.状态))
        elif 类型名=='integer':
            自身._结束(python类型渲染器.渲染受约束标量(节点,'int',自身.状态))
        elif 类型名=='boolean':
            自身._结束(python类型渲染器.渲染受约束标量(节点,'bool',自身.状态))
        elif 类型名=='null':
            自身._结束('None')
        elif 类型名=='array':
            自身._进数组(帧,节点)
        elif 类型名=='object':
            自身._进对象(帧,节点)
        else:
            自身.状态.类型符号.add('Any')
            自身._结束('Any')

    def _进数组(自身,帧:渲染帧,节点:dict):
        '数组没有元素模式或超过嵌套上限时退成宽类型'
        if 'items' not in 节点:
            自身.状态.类型符号.add('Any')
            自身._结束('list[Any]')
            return
        if 帧.列表深度>=列表嵌套上限:
            自身.状态.类型符号.add('Any')
            自身._结束('Any')#超过嵌套上限时不再展开，避免无限类型
            return
        自身._改帧(种类='array',子节点列表=(
            渲染子(节点['items'],帧.类名,帧.列表深度+1),
        ))

    def _进对象(自身,帧:渲染帧,节点:dict):
        '字段名都能作 TypedDict 键时才具名，否则退成宽字典'
        条目列表=tuple((节点['properties'] if 'properties' in 节点 else {}).items())
        if 帧.类名=='' or not all(
                python类型渲染器.是否可作typeddict字段(字段名) for 字段名,子模式 in 条目列表):
            自身.状态.类型符号.add('Any')
            自身._结束('dict[str, Any]')
            return
        if len(条目列表)==0 and ('additionalProperties' not in 节点 or 节点['additionalProperties'] is not False):
            自身.状态.类型符号.add('Any')
            自身._结束('dict[str, Any]')
            return
        已分配=python类型渲染器.分配类名(帧.类名,自身.状态)
        自身.状态.类型符号.add('TypedDict')
        子列表=tuple(
            渲染子(子模式,python类型渲染器.子类名基(已分配,python类型渲染器.驼峰(字段)),1)
            for 字段,子模式 in 条目列表
        )
        自身._改帧(种类='typeddict',节点=节点,已分配=已分配,条目=条目列表,子节点列表=子列表)

    @staticmethod
    def json模式转py(模式节点:object)->str:
        '把 JSON Schema 节点映射成无上下文的 typing 表达式'
        return python类型渲染器().渲染类型(模式节点,'',类型渲染状态())

    @staticmethod
    def 渲染工具sdkpy(模式列表:list)->str:
        '渲染完整 tools:sdk 提示词段（Python 风味）'
        return sdk段落工具.渲染(模式列表)


sdk说明='''## 为 run_code 编写代码

`run_code` 需要两个必填参数：`description`，对程序做什么的简短摘要，以及 `code` —— 一个异步 Python 函数的函数体（顶层 `await` 和 `return` 都可用）。运行时恰好绑定下面声明的两个名字：`tools` 和 `ToolCallError`。其余全部是描述参数与返回类型的静态桩 —— 尤其是 `TypedDict` 类在运行时并不存在，所以用普通 `dict`/`list` JSON 值构造参数：`await tools.name({"field": 1})`，绝不要 `FooArgs(field=1)`，那会抛出 `NameError`。在程序内部：

- 以 `await tools.name(args)` 调用工具 —— 怪异、保留或以下划线开头的名字用下标访问：`await tools["my-tool"](args)`。每次调用都解析为该工具的带类型规范 JSON 值（见下面每个方法的返回类型）。工具参数必须是无损 JSON。
- 失败的工具调用抛出 `ToolCallError`，其 `toolName` 标识失败的工具，其消息可供人阅读 —— 用 `try/except` 包住以处理并继续。
- 相互独立的只读调用可以在 `asyncio.gather` 下重叠（安全调用并发运行；会修改的调用单独运行，按提交顺序）。有依赖的工作用 `await` 串起来。
- 用 `print(...)` 和/或顶层 `return <value>` 给出本次运行的答案；返回值必须是无损 JSON。只有你打印和返回的内容才是程序输出。含图片的成功工具结果会在运行后附上，以便你在下一步查看；其余中间结果不进入对话，所以只提取你需要的部分。

可用工具：'''


class sdk段落工具:
    '把工具模式列表拼成 Python 风味的 tools:sdk 提示词段落'
    @staticmethod
    def 渲染(模式列表:list)->str:
        '渲染完整 tools:sdk 提示词段（Python 风味）'
        def 按名(项:dict)->str:
            '取出工具名供字典序'
            return 项['name']
        # 按工具名排序后，合法标识符成方法，其余写成下标注释
        已排序=sorted(模式列表,key=按名)
        状态=类型渲染状态(类型符号={'Protocol'})#Protocol 必出现在导入里
        成员=[]
        语句数=0
        for 模式项 in 已排序:
            参数类型=python类型渲染器().渲染类型(
                模式项['parameters'],python类型渲染器.驼峰(模式项['name'])+'Args',状态
            )
            输出类型=python类型渲染器().渲染类型(
                模式项['output'],python类型渲染器.驼峰(模式项['name'])+'Output',状态
            )
            名称=模式项['name']
            if (python类型渲染器.是否裸标识符(名称)
                    and 名称 not in 保留字 and not 名称.startswith('_')):
                文档=python类型渲染器.文档行(模式项['description'] if 'description' in 模式项 else None,2)
                if len(文档)>0:
                    成员.append(python类型渲染器.缩进前缀(1)+'async def '+名称+'(self, args: '+参数类型+') -> '+输出类型+':')#有文档时文档字符串就是方法体
                else:
                    成员.append(python类型渲染器.缩进前缀(1)+'async def '+名称+'(self, args: '+参数类型+') -> '+输出类型+': ...')
                成员.extend(文档)
                语句数+=1
            else:
                成员.append(python类型渲染器.缩进前缀(1)+'# tools['+模式校验工具.转json(名称)+'](args: '+参数类型+') -> '+输出类型)
                描述=python类型渲染器.折叠描述(模式项)
                if 描述 is not None:
                    成员.append(python类型渲染器.缩进前缀(1)+'#   '+描述)
        if 语句数>0:
            体行=成员
        else:
            体行=[python类型渲染器.缩进前缀(1)+'pass']+成员
        # 再拼 typing 导入、失败类桩和围栏代码块
        体='\n'.join(体行)
        导入=[符号 for 符号 in 导入顺序 if 符号 in 状态.类型符号]
        if len(状态.类声明)>0:
            类块='\n\n'.join(状态.类声明)+'\n\n'
        else:
            类块=''
        错误声明='class ToolCallError(Exception):\n    toolName: str'
        声明='from typing import '+', '.join(导入)+'\n\n'+错误声明+'\n\n'+类块+'class Tools(Protocol):\n'+体+'\n\ntools: Tools'
        return sdk说明+'\n\n```python\n'+声明+'\n```'

