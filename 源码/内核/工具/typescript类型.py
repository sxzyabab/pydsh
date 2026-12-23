'''把已强制的 JSON Schema 渲染成 TypeScript 类型字面量，并拼出 tools:sdk 提示词段。

模式节点是线协议白名单里的任意 JSON，仍按原键读；渲染出来的类型文本与
渲染帧都是本包自造的值，用不可变数据类表示，展平时用显式工作栈。
'''
from __future__ import annotations
import re
from dataclasses import dataclass as 数据类
from dataclasses import replace as 替换
from .json模式 import 模式校验工具
from .异常 import ts类型渲染错误 as 类型渲染错误

__all__=('ts类型渲染器',)

裸标识符规则=re.compile(r'^[A-Za-z_$][A-Za-z0-9_$]*\Z',re.ASCII)#TS 标识符允许 $

@数据类(frozen=True)
class 渲染文档:
    '一段可嵌套的类型文本。含联合为真时，外层数组要先加括号'
    片段:tuple
    含联合:bool

@数据类(frozen=True)
class 渲染子:
    '渲染帧要下钻的模式节点与缩进层'
    节点:object
    层数:int

@数据类(frozen=True)
class 渲染帧:
    '一帧 TypeScript 模式渲染。子节点、子文档与条目都是元组，改写时整帧替换'
    节点:object
    层数:int
    阶段:str
    种类:object=None
    子节点列表:tuple=()
    子下标:int=0
    子文档:tuple=()
    条目:tuple=()


class ts类型渲染器:
    '把已断言的模式渲染成 TypeScript 类型字面量'
    @staticmethod
    def 渲染键(名称:str)->str:
        '渲染对象键：合法标识符则裸写，否则加引号'
        return 名称 if 裸标识符规则.match(名称) else 模式校验工具.转json(名称)

    @staticmethod
    def 缩进前缀(层数:int)->str:
        '一层 indent 的行前缀（每层两空格）'
        return '  '*层数

    @classmethod
    def 文档行(类,描述:object,层数:int)->list:
        '模式 description 的单行 JSDoc 块；没有描述则无行'
        if not isinstance(描述,str) or len(描述)==0:
            return []
        折叠=' '.join(描述.split())
        折叠=折叠.replace('*/','*\\/')#先转义结束符，避免截断 JSDoc
        return [类.缩进前缀(层数)+'/** '+折叠+' */']

    @staticmethod
    def 渲染标量(值:object)->str:
        '渲染已被统一模式边界校验过的一个标量'
        return 模式校验工具.转json(值)

    @classmethod
    def 渲染受约束标量(类,节点:dict,类型名:str)->str:
        '渲染已校验标量的 const/enum，否则回落到宽类型'
        宽类型='number' if 类型名=='integer' else 类型名#TS 没有 integer，写成 number
        if 'const' in 节点:
            return 类.渲染标量(节点['const'])
        if 'enum' in 节点:
            return ' | '.join(类.渲染标量(项) for 项 in 节点['enum'])
        return 宽类型

    @staticmethod
    def 建类型文档(片段列表:object)->渲染文档:
        '从已捕获片段建一份文档，并保留旧的数组加括号判定'
        含联合=False
        for 片段 in 片段列表:
            if isinstance(片段,str):
                if '|' in 片段 or '&' in 片段:
                    含联合=True
            elif 片段.含联合:
                含联合=True
        return 渲染文档(tuple(片段列表),含联合)

    @classmethod
    def 类型文档(类,*片段:object)->渲染文档:
        '在各调用点不经中间数组建一份小文档'
        return 类.建类型文档(片段)

    @staticmethod
    def 展平类型文档(文档:object)->str:
        '用显式工作栈展平嵌套文档'
        块列表=[]
        任务列表=[文档]
        任务=任务列表.pop() if 任务列表 else None
        while 任务 is not None:
            if isinstance(任务,str):
                块列表.append(任务)
                任务=任务列表.pop() if 任务列表 else None
                continue
            片段列表=任务.片段
            下标=len(片段列表)-1#栈弹出会反序，倒序压入才能保住原序
            while 下标>=0:
                片段=片段列表[下标]
                if 片段 is not None:
                    任务列表.append(片段)
                下标-=1
            任务=任务列表.pop() if 任务列表 else None
        return ''.join(块列表)

    def __init__(自身):
        '建空帧表与空根文档'
        自身.帧表=[]
        自身.根文档=None

    def 渲染已校验模式(自身,模式节点:object,层数:int)->渲染文档:
        '把已断言的模式渲染成可组合文档'
        自身.帧表=[渲染帧(节点=模式节点,层数=层数,阶段='start')]
        自身.根文档=None
        while len(自身.帧表)>0:
            帧=自身.帧表[-1]
            if 帧.阶段=='children':
                自身._走子阶段(帧)
            else:
                自身._走起始阶段(帧)
        if 自身.根文档 is None:
            return ts类型渲染器.类型文档('unknown')
        return 自身.根文档

    def _改帧(自身,**关键字参数:object)->渲染帧:
        '冻结帧不能改字段，写回栈顶后下一轮才读得到'
        新帧=替换(自身.帧表[-1],**关键字参数)
        自身.帧表[-1]=新帧
        return 新帧

    def _结束(自身,文档:object):
        '完成当前帧'
        自身.帧表.pop()
        if len(自身.帧表)==0:
            自身.根文档=文档
            return
        父=自身.帧表[-1]
        自身.帧表[-1]=替换(父,子文档=父.子文档+(文档,))

    def _走子阶段(自身,帧:渲染帧):
        '子阶段把 oneOf、数组和对象收成类型文档'
        if 帧.子下标<len(帧.子节点列表):
            子=帧.子节点列表[帧.子下标]
            if 子 is None:
                raise 类型渲染错误('缺少模式渲染子节点')
            自身._改帧(子下标=帧.子下标+1)
            自身.帧表.append(渲染帧(节点=子.节点,层数=子.层数,阶段='start'))
            return
        if 帧.种类=='oneOf':
            自身._收联合(帧)
        elif 帧.种类=='array':
            自身._收数组(帧)
        else:
            自身._收对象(帧)

    def _收联合(自身,帧:渲染帧):
        '联合各支用竖线连起来'
        片段=[]
        下标=0
        while 下标<len(帧.子文档):
            if 下标>0:
                片段.append(' | ')
            子文档=帧.子文档[下标]
            if 子文档 is not None:
                片段.append(子文档)
            下标+=1
        自身._结束(ts类型渲染器.建类型文档(片段))

    def _收数组(自身,帧:渲染帧):
        '联合或交叉不加括号时 [] 只绑最后一项'
        子=帧.子文档[0] if len(帧.子文档)>0 else None
        if 子 is None:
            raise 类型渲染错误('缺少数组元素类型')
        if 子.含联合:
            自身._结束(ts类型渲染器.类型文档('(',子,')[]'))
            return
        自身._结束(ts类型渲染器.类型文档(子,'[]'))

    def _收对象(自身,帧:渲染帧):
        '按条目与子文档拼出对象字面量，未关闭额外属性时与任意 JSON 记录交叉'
        必填=set(帧.节点.get('required') or ())
        片段=['{']
        下标=0
        while 下标<len(帧.条目):
            条目=帧.条目[下标]
            子=帧.子文档[下标]
            if 条目 is None or 子 is None:
                raise 类型渲染错误('缺少对象属性类型')
            名称,属性节点=条目
            for 行 in ts类型渲染器.文档行(属性节点.get('description'),帧.层数+1):
                片段.append('\n')
                片段.append(行)
            可选='' if 名称 in 必填 else '?'
            片段.append('\n')
            片段.append(ts类型渲染器.缩进前缀(帧.层数+1)+ts类型渲染器.渲染键(名称)+可选+': ')
            片段.append(子)
            片段.append(';')
            下标+=1
        片段.append('\n')
        片段.append(ts类型渲染器.缩进前缀(帧.层数)+'}')
        已声明=ts类型渲染器.建类型文档(片段)
        if 帧.节点.get('additionalProperties') is False:
            自身._结束(已声明)
            return
        自身._结束(ts类型渲染器.类型文档(已声明,' & Record<string, JsonValue>'))

    def _走起始阶段(自身,帧:渲染帧):
        '起始阶段按 oneOf 或 type 压子帧'
        节点=帧.节点
        if 节点.get('oneOf') is not None:
            自身._改帧(
                种类='oneOf',
                子节点列表=tuple(渲染子(子,帧.层数) for 子 in 节点['oneOf']),
                子文档=(),阶段='children',
            )
            return
        if 'type' not in 节点:
            自身._结束(ts类型渲染器.类型文档('JsonValue'))
            return
        类型名=节点['type']
        if 类型名 in ('string','number','integer','boolean','null'):
            自身._结束(ts类型渲染器.类型文档(ts类型渲染器.渲染受约束标量(节点,类型名)))
        elif 类型名=='array':
            自身._进数组(帧,节点)
        elif 类型名=='object':
            自身._进对象(帧,节点)
        else:
            自身._结束(ts类型渲染器.类型文档('unknown'))

    def _进数组(自身,帧:渲染帧,节点:dict):
        '数组没有 items 时退成任意 JSON 数组'
        if 'items' not in 节点:
            自身._结束(ts类型渲染器.类型文档('JsonValue[]'))
            return
        自身._改帧(
            种类='array',子节点列表=(渲染子(节点['items'],帧.层数),),
            子文档=(),阶段='children',
        )

    def _进对象(自身,帧:渲染帧,节点:dict):
        '空对象按开放与否给两种记录类型，否则压属性子帧'
        开放=节点.get('additionalProperties') is not False
        条目列表=tuple((节点.get('properties') or {}).items())
        if len(条目列表)==0:
            自身._结束(ts类型渲染器.类型文档(
                'Record<string, JsonValue>' if 开放 else 'Record<string, never>'
            ))
            return
        自身._改帧(
            种类='object',条目=条目列表,
            子节点列表=tuple(渲染子(子,帧.层数+1) for 键,子 in 条目列表),
            子文档=(),阶段='children',
        )

    @staticmethod
    def json模式转ts(模式节点:object,层数:int=0)->str:
        '把一个已强制的 JSON-Schema 节点映射成 TypeScript 类型字面量；畸形输入降为 unknown'
        try:
            模式校验工具.断言受支持(模式节点)
            return ts类型渲染器.展平类型文档(
                ts类型渲染器().渲染已校验模式(模式节点,层数)
            )
        except Exception:
            return 'unknown'

    @staticmethod
    def 渲染工具sdk(模式列表:list)->str:
        '渲染完整 tools:sdk 提示词段落'
        return sdk段落工具.渲染(模式列表)


sdk说明='''## 为 run_code 编写代码

`run_code` 需要两个必填参数：`description`，对程序做什么的简短摘要，以及 `code` —— 一个异步 TypeScript 函数的函数体（仅可擦除语法 —— 不要 `enum` 或命名空间；类型注解仅供参考，代码在去掉类型后运行）。下面的声明是本程序的 SDK 绑定。声明不会使该名字成为可直接调用的工具；只有作为单独工具模式提供的名字才可以直接调用。'''
sdk程序说明='''在程序内部：

- 以 `await tools.name(args)` 调用工具 —— 怪异名字用引号访问：`tools["my-tool"](args)`。每次调用都解析为该工具的带类型规范 JSON 值。工具参数必须是无损 JSON。
- 失败的工具调用以 `ToolCallError` 拒绝，其 `toolName` 标识失败的工具，其 `message` 可供人阅读 —— 用 `try/catch` 处理并继续。
- 相互独立的只读调用可以在 `Promise.all` 下重叠（安全调用并发运行；会修改的调用单独运行，按提交顺序）。有依赖的工作用 `await` 串起来。
- 用 `return` 和/或 `console.log(...)` 产出结果。只有你打印或返回的内容才是程序输出。含图片的成功工具结果会在运行后附上，以便你在下一步查看；其余中间结果不进入对话，所以只提取你需要的部分。

仅程序内的 SDK 绑定：'''


class sdk段落工具:
    '把工具模式列表拼成 tools:sdk 提示词段落'
    @staticmethod
    def 接受示例字符串(模式节点:object,值:str)->bool:
        '字符串模式是否接受这条示例字面量'
        if not isinstance(模式节点,dict) or 模式节点.get('type')!='string':
            return False
        if 'const' in 模式节点 and 模式节点['const']!=值:
            return False
        if 'enum' in 模式节点 and 值 not in 模式节点['enum']:
            return False
        return True

    @classmethod
    def 渲染bash示例(类,模式列表:list)->str:
        '仅当字面参数满足当前 bash 模式时给出示例'
        # 找不到 bash，或参数不是对象时不给示例
        bash=None
        for 模式项 in 模式列表:
            if 模式项['name']=='bash':
                bash=模式项
                break
        if bash is None:
            return ''
        参数=bash['parameters']
        if not isinstance(参数,dict) or 参数.get('type')!='object':
            return ''
        # 必填项只能是 command 与 description，且示例字面量必须被模式接受
        必填=参数['required'] if 'required' in 参数 and 参数['required'] is not None else ()
        for 名 in 必填:
            if 名!='command' and 名!='description':
                return ''
        属性=参数['properties'] if 'properties' in 参数 else None
        if not isinstance(属性,dict):
            return ''
        if not 类.接受示例字符串(属性.get('command'),'pwd'):
            return ''
        需要描述='description' in 必填
        if 需要描述 and not 类.接受示例字符串(属性.get('description'),'显示当前目录'):
            return ''
        描述="description: '显示当前目录', " if 需要描述 else ''
        return ' 没有单独提供 `bash` 模式时，在 `run_code` 里调用已声明的 `bash` 绑定：\n\n`run_code({ description: "显示当前目录", code: "return await tools.bash({ '+描述+"command: 'pwd' })\" })"+'`'

    @classmethod
    def 渲染(类,模式列表:list)->str:
        '渲染完整 tools:sdk 提示词段落'
        def 按名(项:dict)->str:
            '取出工具名供字典序'
            return 项['name']
        # 先按名收集参数与输出成员
        已排序=sorted(模式列表,key=按名)
        参数成员=[]
        输出成员=[]
        for 模式项 in 已排序:
            参数成员.extend(ts类型渲染器.文档行(模式项.get('description'),1))
            参数成员.append(ts类型渲染器.缩进前缀(1)+ts类型渲染器.渲染键(模式项['name'])+': '+ts类型渲染器.json模式转ts(模式项['parameters'],1)+';')
            输出成员.append(ts类型渲染器.缩进前缀(1)+ts类型渲染器.渲染键(模式项['name'])+': '+ts类型渲染器.json模式转ts(模式项['output'],1)+';')
        # 再拼成接口、错误类，并包进 ts 围栏
        if len(参数成员)>0:
            参数映射='interface ToolArgsMap {\n'+'\n'.join(参数成员)+'\n}'
        else:
            参数映射='interface ToolArgsMap {}'
        if len(输出成员)>0:
            输出映射='interface ToolOutputMap {\n'+'\n'.join(输出成员)+'\n}'
        else:
            输出映射='interface ToolOutputMap {}'
        错误类='\n'.join(['declare class ToolCallError extends Error {','  readonly name: "ToolCallError";','  readonly toolName: ToolName;','}'])
        工具常量='\n'.join(['declare const tools: {','  [K in ToolName]: (args: ToolArgsMap[K]) => Promise<ToolOutputMap[K]>;','}'])
        声明='\n\n'.join([参数映射,输出映射,'type ToolName = keyof ToolOutputMap',错误类,工具常量])
        json值别名='type JsonValue = null | boolean | number | string | JsonValue[] | { [key: string]: JsonValue }'
        return sdk说明+类.渲染bash示例(已排序)+'\n\n'+sdk程序说明+'\n\n```ts\n'+json值别名+'\n\n'+声明+'\n```'

