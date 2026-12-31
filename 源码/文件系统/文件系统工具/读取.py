'面向模型的 UTF-8 读取'
from __future__ import annotations
lazy from dataclasses import dataclass as 数据类
lazy from typing import TYPE_CHECKING as 仅类型检查,Annotated
lazy import math,re
lazy from .读取渲染 import (
    读窗口构建器,
    读取输出格式化工具,
    文本行,
    窗口请求,
    读取展示,
)
lazy from .读取目标 import 读取目标解析器
lazy from ..文件系统 import 文件系统错误,存在观察载荷
lazy from .异常 import 工具文件系统错误
lazy from ...内核.工具 import 线上键
if 仅类型检查:
    from ...依赖.cordis import 上下文
    from ...内核.工具 import 工具执行

@数据类(frozen=True)
class 读取出参:
    'read 的输出'
    路径:str
    偏移:int
    行列表:tuple
    总行数:int

    def 转字典(自身)->dict:
        '写成线协议值'
        return {
            'path':自身.路径,
            'offset':自身.偏移,
            'lines':[{'number':行.行号,'text':行.文本} for 行 in 自身.行列表],
            'totalLines':自身.总行数,
        }


读取行数上限=2000#默认读取行数上限
流最小字节数=10*1024*1024#默认10MiB起流式读取
读取信封正文=re.compile(r'^<path>[^\n]*</path>\n<type>file</type>\n<content>\n([\s\S]*)\n</content>\Z')#\Z 不吃末尾换行
读取提示文本=(
    '用 read 工具检查文本文件，不要用 cat 这类 shell 命令。大文件用 offset 和 limit 接着读。'
)


class 读取参数解析器:
    '把模型给的读参数收成正整数，校验类型声明表达不了的约束'

    @staticmethod
    def 解析正整数(参数值:object,参数名:str)->int:
        '把工具参数收成正整数。布尔不是整数；消息键名保持英文'
        if isinstance(参数值,bool):#bool 是 int 的子类
            raise 工具文件系统错误(f'{参数名} 必须是正整数')
        if isinstance(参数值,int) and 参数值>=1:
            return 参数值
        if isinstance(参数值,float) and math.isfinite(参数值) and 参数值.is_integer() and 参数值>=1:
            return int(参数值)
        raise 工具文件系统错误(f'{参数名} 必须是正整数')

    @staticmethod
    def 收窗口(路径:str,偏移:object,行数:object,最大行数:int)->tuple:
        '收成 (偏移, 行数)：offset 缺省 1，limit 缺省部署上限且不得超'
        if len(路径.strip())==0:
            raise 工具文件系统错误('file_path 必须是非空字符串')
        收偏移=1 if 偏移 is None else 读取参数解析器.解析正整数(偏移,'offset')
        收行数=最大行数 if 行数 is None else 读取参数解析器.解析正整数(行数,'limit')
        if 收行数>最大行数:
            raise 工具文件系统错误(f'limit 不得超过 {最大行数}')
        return 收偏移,收行数


class 读取工具:
    '登记 read 工具：参数解析、执行与模型可见信封'

    @staticmethod
    def 应用读取工具(上下文:上下文,上限:dict,启用:bool=True):
        '注册 read 工具及其系统提示词指引；禁用时仍登记并返回明确错误'
        def 段落文本(上下文元:dict)->str:
            '本作用域无 read 或已禁用则空'
            作用域=上下文元['scope'] if 'scope' in 上下文元 else None
            if not 启用 or 上下文.tools.获取('read',作用域) is None:
                return ''
            return 读取提示文本
        上下文.systemPrompt.段落(
            'tool:read',
            上下文.systemPrompt.获取段落顺序('TOOL_READ'),#中央段落顺序
            段落文本,
        )

        def 渲染(_参数:dict,结果值:读取出参)->list:
            '行窗口没满且还没到文件尾，就是按字节截断'
            窗口行=tuple(文本行.解析({'number':行.行号,'text':行.文本}) for 行 in 结果值.行列表)
            if len(窗口行)>0:
                末行=窗口行[-1].行号
            else:
                末行=max(0,结果值.偏移-1)
            因字节截断=末行<结果值.总行数 and len(窗口行)<上限['行数']
            展示=读取展示(结果值.偏移,窗口行,结果值.总行数,因字节截断)
            return [{'type':'text','text':读取输出格式化工具.格式化读取输出(结果值.路径,展示)}]

        @上下文.tools.登记(名称='read',渲染=渲染,可并行=lambda _参数: True)
        def 读取(
            路径:Annotated[str,线上键('file_path'),'要读取的路径，由文件系统后端解析。'],
            偏移:Annotated[float|None,线上键('offset'),'要返回的第一行，从 1 开始。默认 1。']=None,
            行数:Annotated[float|None,线上键('limit'),'最多返回的行数。默认与上限都是部署配置的行数上限。']=None,
            *,
            执行:工具执行,
        )->读取出参:
            '读取 UTF-8 文本文件，并返回带行号的内容。'
            if not 启用:
                raise 工具文件系统错误('read 工具已被禁用')
            收偏移,收行数=读取参数解析器.收窗口(路径,偏移,行数,上限['行数'])
            解析结果=读取目标解析器.解析普通读取目标(上下文,执行,路径)
            目标=解析结果.目标
            信息=解析结果.信息
            字节数=信息.大小
            if 字节数 is None or 字节数>=上限['流最小字节数']:
                块列表=上下文.fs.流文本(目标)
            else:
                块列表=[上下文.fs.读取文本(目标)]
            窗口=读窗口构建器.构建窗口(
                块列表,
                窗口请求(收偏移,收行数,上限['最大行长'],上限['最大字节']),
                目标.展示路径,
            )
            上下文.广播('fs/observed',目标,存在观察载荷(信息.版本),执行)
            return 读取出参(上下文.fs.进程路径(目标),收偏移,窗口.窗口行,窗口.总行数)

        return 读取
