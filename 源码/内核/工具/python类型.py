import json,re,unicodedata
from dataclasses import dataclass as 数据类
from dataclasses import replace as 替换
from .json模式 import 断言受支持json模式,转json
from .异常 import python类型渲染错误 as 类型渲染错误

__all__=('json模式转py','渲染工具sdkpy')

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
安全整数上限=2**53-1#JS 安全整数上限

@数据类(frozen=True)
class 类型渲染状态:
    '一次渲染收集的类声明、已占用类名、碰撞计数与 typing 导入'
    类声明:list
    已用类名:set
    下一类号:dict
    类型符号:set

@数据类(frozen=True)
class 渲染子:
    '渲染帧要下钻的模式、类名前缀与 list 深度'
    模式:object
    类名:str
    列表深度:int

@数据类(frozen=True)
class 渲染帧:
    '一帧 Python 类型渲染。阶段从 start 转到 children 后才收类型文本'
    模式:object
    类名:str
    阶段:str
    种类:object
    节点:object
    列表深度:int
    子节点列表:list
    子下标:int
    子类型:list
    条目:list
    已分配:object

def 是否裸标识符(名称):
    '名字能否作为裸 Python 标识符发出'
    return 名称.isidentifier() and unicodedata.normalize('NFKC',名称)==名称#NFKC 后仍须与原文相同

def 缩进前缀(层数):
    'indent 层行前缀（每层四空格）'
    return '    '*层数

def 转义不可打印(字符):
    'Cc 控制转成 \\xNN'
    return '\\x'+format(ord(字符),'02x')

def 转义代理(字符):
    '未配对代理转成 \\uNNNN'
    return '\\u'+format(ord(字符),'04x')

def 折叠描述(模式节点):
    '模式节点折叠成单行的 description'
    描述=模式节点['description'] if 'description' in 模式节点 else None
    if not isinstance(描述,str):
        return None
    折叠=re.sub(r'\s+',' ',描述,count=0,flags=re.ASCII)
    折叠=不可打印.sub(转义不可打印,折叠)
    折叠=未配对代理.sub(转义代理,折叠)
    折叠=折叠.strip()
    return None if len(折叠)==0 else 折叠

def 文档行(描述,层数):
    '工具 description 的单行文档字符串；没有则无行'
    折叠=折叠描述({'description':描述})
    if 折叠 is None:
        return []
    转义=折叠.replace('\\','\\\\').replace('"','\\"')#先反斜杠，避免二次转义引号
    return [缩进前缀(层数)+'"""'+转义+'"""']

def 是否续写(字符):
    '字符能否出现在标识符续写位置'
    return ('x'+字符).isidentifier()#前置 x 才能测续写位

def 驼峰(原始):
    '把名字 CamelCase 成 Python 类型标识符'
    段列表=[]
    当前=[]
    for 字符 in 原始:
        if 字符=='_' or not 是否续写(字符):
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

def 截断类名基(基名):
    '把类名基截到上限'
    if len(基名)<=类名基上限:
        return 基名
    截断=基名[:类名基上限]
    if 截断 and 0xD800<=ord(截断[-1])<=0xDBFF:
        return 截断[:-1]#丢掉被切开的高代理
    return 截断

def 分配类名(基名,状态):
    '从基名预约唯一类名，碰撞时加后缀'
    截断=截断类名基(基名)
    名称=截断
    if 名称 in 状态.已用类名:
        序号=状态.下一类号.get(截断,2)
        while (截断+str(序号)) in 状态.已用类名:
            序号+=1
        名称=截断+str(序号)
        状态.下一类号[截断]=序号+1
    状态.已用类名.add(名称)
    return 名称

def 子类名基(基名,片段):
    '把子名片段接到父类名基上'
    return 截断类名基(unicodedata.normalize('NFKC',基名+片段))

def python标量(值):
    '把已校验标量渲染成 Python 字面量文本'
    if 值 is True:
        return 'True'
    if 值 is False:
        return 'False'
    if isinstance(值,str):
        return 转json(值)
    if isinstance(值,int) and not isinstance(值,bool) and abs(值)>安全整数上限:
        return str(值)#超过 JS 安全整数时用十进制，避免浮点
    if isinstance(值,float) and 值.is_integer() and abs(值)>安全整数上限:
        return str(int(值))
    if 值 is None:
        return 'None'#null 标量到不了渲染，留给模式边界
    return str(值)

def 渲染受约束标量(节点,宽类型,状态):
    '把已校验标量 const/enum 渲染成 Literal，否则回落宽类型'
    if 'const' in 节点:
        状态.类型符号.add('Literal')
        return 'Literal['+python标量(节点['const'])+']'
    if 'enum' in 节点:
        状态.类型符号.add('Literal')
        return 'Literal['+', '.join(python标量(项) for 项 in 节点['enum'])+']'
    return 宽类型

def 建渲染帧(模式节点,类名,列表深度):
    '建一帧 Python 类型渲染'
    return 渲染帧(
        模式=模式节点,类名=类名,阶段='start',种类=None,节点=None,
        列表深度=列表深度,子节点列表=[],子下标=0,子类型=[],条目=[],已分配=None,
    )

def 是否可作typeddict字段(名称):
    '字段名能否作为类语法 TypedDict 字段'
    if not 是否裸标识符(名称):
        return False
    if 名称 in 保留字:
        return False
    if 名称.startswith('__') and not 名称.endswith('__'):
        return False#双下划线开头会被名字修饰
    return True

def 渲染类型实现(模式节点,类名,状态):
    '把一个 JSON Schema 节点映射成 Python 类型表达式'
    断言受支持json模式(模式节点)
    帧列表=[建渲染帧(模式节点,类名,0)]
    根结果=None
    def 改帧(帧,**关键字参数):
        '冻结帧不能改字段，写回栈顶后下一轮才读得到'
        新帧=替换(帧,**关键字参数)
        帧列表[-1]=新帧
        return 新帧
    def 结束(类型文本):
        '结束当前帧'
        nonlocal 根结果
        帧列表.pop()
        if len(帧列表)==0:
            根结果=类型文本
        else:
            帧列表[-1].子类型.append(类型文本)
    while len(帧列表)>0:
        帧=帧列表[-1]
        # 子阶段把 oneOf、数组和 TypedDict 收成类型文本
        if 帧.阶段=='children':
            if 帧.子下标<len(帧.子节点列表):
                子=帧.子节点列表[帧.子下标]#下一子
                if 子 is None:
                    raise 类型渲染错误('缺少 Python 渲染子节点')#子缺失
                改帧(帧,子下标=帧.子下标+1)#前进
                帧列表.append(建渲染帧(子.模式,子.类名,子.列表深度))#压入子
                continue
            if 帧.种类=='oneOf':
                联合=''
                下标=0
                for 子类型 in 帧.子类型:
                    联合=子类型 if 下标==0 else 联合+' | '+子类型
                    下标+=1
                结束(联合)
                continue
            if 帧.种类=='array':
                元素=帧.子类型[0] if len(帧.子类型)>0 else 'Any'
                结束('list['+元素+']')
                continue
            节点=帧.节点
            名称=帧.已分配
            if 节点 is None or 名称 is None:
                raise 类型渲染错误('缺少 TypedDict 帧状态')
            必填=set(节点['required'] if 'required' in 节点 else [])
            行列表=['class '+名称+'(TypedDict):']
            下标=0
            while 下标<len(帧.条目):
                条目=帧.条目[下标]
                字段类型=帧.子类型[下标] if 下标<len(帧.子类型) else None
                if 条目 is None or 字段类型 is None:
                    raise 类型渲染错误('缺少 TypedDict 字段类型')
                字段,字段模式=条目
                描述=折叠描述(字段模式)
                if 描述 is not None:
                    行列表.append(缩进前缀(1)+'# '+描述)
                if 字段 in 必填:
                    行列表.append(缩进前缀(1)+字段+': '+字段类型)
                else:
                    状态.类型符号.add('NotRequired')
                    行列表.append(缩进前缀(1)+字段+': NotRequired['+字段类型+']')
                下标+=1
            if 'additionalProperties' not in 节点 or 节点['additionalProperties'] is not False:
                行列表.append(缩进前缀(1)+'# Additional keys beyond those declared are allowed.')
            if len(行列表)==1:
                行列表.append(缩进前缀(1)+'pass')
            状态.类声明.append('\n'.join(行列表))
            结束(名称)
            continue
        # 起始阶段按 oneOf 或 type 压子帧；空类名不能具名
        帧=改帧(帧,阶段='children')
        节点=帧.模式
        if 'oneOf' in 节点:
            子列表=[]
            支下标=0
            for 支 in 节点['oneOf']:
                子列表.append(渲染子(支,子类名基(帧.类名,str(支下标+1)),帧.列表深度))
                支下标+=1
            改帧(帧,种类='oneOf',子节点列表=子列表)
            continue
        if 'type' not in 节点:
            状态.类型符号.add('Any')
            结束('Any')
            continue
        类型名=节点['type']
        if 类型名=='string':
            结束(渲染受约束标量(节点,'str',状态))
        elif 类型名=='number':
            结束(渲染受约束标量(节点,'float',状态))
        elif 类型名=='integer':
            结束(渲染受约束标量(节点,'int',状态))
        elif 类型名=='boolean':
            结束(渲染受约束标量(节点,'bool',状态))
        elif 类型名=='null':
            结束('None')
        elif 类型名=='array':
            if 'items' not in 节点:
                状态.类型符号.add('Any')
                结束('list[Any]')
            elif 帧.列表深度>=列表嵌套上限:
                状态.类型符号.add('Any')
                结束('Any')#超过嵌套上限时不再展开，避免无限类型
            else:
                改帧(帧,种类='array',子节点列表=[渲染子(节点['items'],帧.类名,帧.列表深度+1)])
        elif 类型名=='object':
            条目列表=list((节点['properties'] if 'properties' in 节点 else {}).items())
            全部可字段=True
            for 字段名,子模式 in 条目列表:
                if not 是否可作typeddict字段(字段名):
                    全部可字段=False
                    break
            if 类名=='' or not 全部可字段:
                状态.类型符号.add('Any')
                结束('dict[str, Any]')
            elif len(条目列表)==0 and ('additionalProperties' not in 节点 or 节点['additionalProperties'] is not False):
                状态.类型符号.add('Any')
                结束('dict[str, Any]')
            else:
                帧=改帧(
                    帧,种类='typeddict',节点=节点,
                    已分配=分配类名(帧.类名,状态),条目=条目列表,
                )
                状态.类型符号.add('TypedDict')
                子列表=[]
                for 字段,子模式 in 条目列表:
                    子列表.append(渲染子(子模式,子类名基(帧.已分配 or '',驼峰(字段)),1))
                改帧(帧,子节点列表=子列表)
        else:
            状态.类型符号.add('Any')
            结束('Any')
    if 根结果 is None:
        return 'Any'
    return 根结果

def 渲染类型(模式节点,类名,状态):
    '映射类型；不受支持或畸形模式降为 Any'
    try:
        return 渲染类型实现(模式节点,类名,状态)
    except Exception:
        状态.类型符号.add('Any')
        return 'Any'

def json模式转py(模式节点):
    '把 JSON Schema 节点映射成无上下文的 typing 表达式'
    return 渲染类型(模式节点,'',类型渲染状态([],set(),{},set()))

sdk说明='''## 为 run_code 编写代码

`run_code` 需要两个必填参数：`description`，对程序做什么的简短摘要，以及 `code` —— 一个异步 Python 函数的函数体（顶层 `await` 和 `return` 都可用）。运行时恰好绑定下面声明的两个名字：`tools` 和 `ToolCallError`。其余全部是描述参数与返回类型的静态桩 —— 尤其是 `TypedDict` 类在运行时并不存在，所以用普通 `dict`/`list` JSON 值构造参数：`await tools.name({"field": 1})`，绝不要 `FooArgs(field=1)`，那会抛出 `NameError`。在程序内部：

- 以 `await tools.name(args)` 调用工具 —— 怪异、保留或以下划线开头的名字用下标访问：`await tools["my-tool"](args)`。每次调用都解析为该工具的带类型规范 JSON 值（见下面每个方法的返回类型）。工具参数必须是无损 JSON。
- 失败的工具调用抛出 `ToolCallError`，其 `toolName` 标识失败的工具，其消息可供人阅读 —— 用 `try/except` 包住以处理并继续。
- 相互独立的只读调用可以在 `asyncio.gather` 下重叠（安全调用并发运行；会修改的调用单独运行，按提交顺序）。有依赖的工作用 `await` 串起来。
- 用 `print(...)` 和/或顶层 `return <value>` 给出本次运行的答案；返回值必须是无损 JSON。只有你打印和返回的内容才是程序输出。含图片的成功工具结果会在运行后附上，以便你在下一步查看；其余中间结果不进入对话，所以只提取你需要的部分。

可用工具：'''

def 渲染工具sdkpy(模式列表):
    '渲染完整 tools:sdk 提示词段（Python 风味）'
    def 按名(项):
        '取出工具名供字典序'
        return 项['name']
    # 按工具名排序后，合法标识符成方法，其余写成下标注释
    已排序=sorted(模式列表,key=按名)
    状态=类型渲染状态([],set(),{},set(['Protocol']))#Protocol 必出现在导入里
    成员=[]
    语句数=0
    for 模式项 in 已排序:
        参数类型=渲染类型(模式项['parameters'],驼峰(模式项['name'])+'Args',状态)
        输出类型=渲染类型(模式项['output'],驼峰(模式项['name'])+'Output',状态)
        名称=模式项['name']
        if 是否裸标识符(名称) and 名称 not in 保留字 and not 名称.startswith('_'):
            文档=文档行(模式项['description'] if 'description' in 模式项 else None,2)
            if len(文档)>0:
                成员.append(缩进前缀(1)+'async def '+名称+'(self, args: '+参数类型+') -> '+输出类型+':')#有文档时文档字符串就是方法体
            else:
                成员.append(缩进前缀(1)+'async def '+名称+'(self, args: '+参数类型+') -> '+输出类型+': ...')
            成员.extend(文档)
            语句数+=1
        else:
            成员.append(缩进前缀(1)+'# tools['+转json(名称)+'](args: '+参数类型+') -> '+输出类型)
            描述=折叠描述(模式项)
            if 描述 is not None:
                成员.append(缩进前缀(1)+'#   '+描述)
    if 语句数>0:
        体行=成员
    else:
        体行=[缩进前缀(1)+'pass']+成员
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
