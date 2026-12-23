'面向模型的 UTF-8 读取'
from __future__ import annotations
from typing import TYPE_CHECKING as 仅类型检查
import math,re
from dataclasses import dataclass as 数据类
from ...内核.工具 import 工具定义工具
from .读取渲染 import (
    读窗口构建器,
    读取输出格式化工具,
    文本行,
    读窗口元数据工具,
    窗口请求,
    读取展示,
)
from .读取目标 import 读取目标解析器
from ..文件系统 import 文件系统错误,存在观察载荷
from .异常 import 工具文件系统错误,失败收成工具
if 仅类型检查:
    from ...依赖.cordis import 上下文
    from ...内核.工具 import 工具执行

@数据类(frozen=True)
class 读输入:
    '读工具收成的路径与窗口'
    路径:str
    偏移:int
    行数:int

读取行数上限=2000#默认读取行数上限
流最小字节数=10*1024*1024#默认10MiB起流式读取
读取信封正文=re.compile(r'^<path>[^\n]*</path>\n<type>file</type>\n<content>\n([\s\S]*)\n</content>\Z')#\Z 不吃末尾换行
读取提示文本=(
    '用 read 工具检查文本文件，不要用 cat 这类 shell 命令。大文件用 offset 和 limit 接着读。'
)

class 读取参数解析器:
    '把模型给的读参数收成读输入，校验 schema 表达不了的约束'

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
    def 解析读取参数(参数:dict,最大行数:int)->读输入:
        'offset 缺省为 1，limit 缺省为部署上限，且不得超过该上限'
        if len(参数['file_path'].strip())==0:
            raise 工具文件系统错误('file_path 必须是非空字符串')
        偏移=1 if 'offset' not in 参数 or 参数['offset'] is None else 读取参数解析器.解析正整数(参数['offset'],'offset')#缺席或 null 从第 1 行
        行数=最大行数 if 'limit' not in 参数 or 参数['limit'] is None else 读取参数解析器.解析正整数(参数['limit'],'limit')
        if 行数>最大行数:
            raise 工具文件系统错误(f'limit 不得超过 {最大行数}')
        return 读输入(参数['file_path'],偏移,行数)

class 读取工具:
    '登记 read 工具：参数解析、执行、模型可见信封与读卡片'

    @staticmethod
    def 取窗口行(结果值:dict)->tuple:
        '结果值里的行是线协议 dict，进呈现只转这一次'
        return tuple(文本行.解析({'number':行项['number'],'text':行项['text']}) for 行项 in 结果值['lines'])#只取声明键，保持旧 从原始 忽略未知键的语义

    @staticmethod
    def 应用读取工具(上下文:上下文,上限:dict,启用:bool=True):
        '注册 read 工具及其系统提示词指引；禁用时仍登记并返回明确错误'
        def 段落文本(上下文元:dict)->str:
            '本作用域无 read 或已禁用则空'
            作用域=上下文元['scope'] if 'scope' in 上下文元 else None
            if not 启用 or 上下文.tools.获取('read',作用域) is None:
                return ''
            return 读取提示文本
        上下文.systemPrompt.段落({
            'name':'tool:read',
            'order':上下文.systemPrompt.获取段落顺序('TOOL_READ'),#中央段落顺序
            'text':段落文本,
        })
        def 渲染(参数:dict,结果值:dict)->list:
            '行窗口没满且还没到文件尾，就是按字节截断'
            输入=读取参数解析器.解析读取参数(参数,上限['行数'])
            窗口行=读取工具.取窗口行(结果值)
            if len(窗口行)>0:
                末行=窗口行[-1].行号
            else:
                末行=max(0,结果值['offset']-1)
            因字节截断=len(窗口行)<输入.行数 and 末行<结果值['totalLines']
            展示=读取展示(结果值['offset'],窗口行,结果值['totalLines'],因字节截断)
            return [{'type':'text','text':读取输出格式化工具.格式化读取输出(结果值['path'],展示)}]
        def 呈现元数据(参数:dict,结果值:dict)->dict:
            '有扩展名语言时才写入 lang'
            语言=读取输出格式化工具.路径语言(结果值['path'])
            元数据={
                'path':结果值['path'],
                'offset':结果值['offset'],
                'lines':[行项.转字典() for 行项 in 读取工具.取窗口行(结果值)],
                'totalLines':结果值['totalLines'],
            }
            if 语言 is not None:
                元数据['lang']=语言
            return 元数据
        def 执行(参数:dict,执行上下文:工具执行)->dict:
            '未知大小或达到流式阈值时按块读，否则整文件读成一块'
            try:
                if not 启用:
                    raise 工具文件系统错误('read 工具已被禁用')
                输入=读取参数解析器.解析读取参数(参数,上限['行数'])
                解析结果=读取目标解析器.解析普通读取目标(上下文,执行上下文,输入.路径)
                目标=解析结果.目标
                信息=解析结果.信息
                字节数=信息.大小
                if 字节数 is None or 字节数>=上限['流最小字节数']:
                    块列表=上下文.fs.流文本(目标)
                else:
                    块列表=[上下文.fs.读取文本(目标)]
                窗口=读窗口构建器.构建窗口(
                    块列表,
                    窗口请求(输入.偏移,输入.行数,上限['最大行长'],上限['最大字节']),
                    目标.展示路径,
                )
                结局={
                    'path':上下文.fs.进程路径(目标),
                    'offset':输入.偏移,
                    'lines':[行项.转字典() for 行项 in 窗口.窗口行],
                    'totalLines':窗口.总行数,
                }
                上下文.广播('fs/observed',目标,存在观察载荷(信息.版本),执行上下文)
                return 结局
            except (文件系统错误,工具文件系统错误) as 错误:
                失败收成工具.收成工具失败(错误)
        def 呈现结果(参数:dict,结果:dict)->dict|None:
            '错误、畸形 meta 或正文不是 read 信封时不展示卡片'
            if 'isError' in 结果 and 结果['isError']:
                return None
            元数据=读窗口元数据工具.从元数据读取窗口(结果['meta'] if 'meta' in 结果 else None)
            if 元数据 is None:
                return None
            内容=结果['content']
            唯一=内容[0] if len(内容)==1 else None
            文本=唯一['text'] if 唯一 is not None and 'type' in 唯一 and 唯一['type']=='text' else None
            if 文本 is None:
                return None
            匹配=读取信封正文.match(文本)
            if 匹配 is None:
                return None
            卡片={
                'card':'read',
                'path':元数据.路径,
                'offset':元数据.偏移,
                'lines':[行项.转字典() for 行项 in 元数据.窗口行],
                'totalLines':元数据.总行数,
                'content':[{'type':'text','text':匹配.group(1)}],
            }
            if 元数据.语言 is not None:
                卡片['lang']=元数据.语言
            return 卡片
        def 呈现调用(参数:dict)->dict:
            '标题带上请求的行窗口；没有 offset 和 limit 时只写路径'
            偏移=参数['offset'] if 'offset' in 参数 else None
            行数=参数['limit'] if 'limit' in 参数 else None
            if 行数 is not None and 行数>0:
                起点=1 if 偏移 is None else 偏移
                窗口='（第 '+str(起点)+'–'+str(起点+行数-1)+' 行）'
            elif 偏移 is not None:
                窗口='（从第 '+str(偏移)+' 行起）'
            else:
                窗口=''
            return {
                'card':'generic',
                'title':'读取 '+参数['file_path']+窗口,
                'kind':'read',
                'locations':[{'path':参数['file_path'],'line':1 if 偏移 is None else 偏移}],
            }
        def 并发安全(参数:dict)->bool:
            return True
        上下文.tools.登记(工具定义工具.定义工具({
            'name':'read',
            'description':'读取 UTF-8 文本文件，并返回带行号的内容。',
            'parameters':{
                'file_path':{'type':'string','required':True,'description':'要读取的路径，由文件系统后端解析。'},
                'offset':{'type':'number','description':'要返回的第一行，从 1 开始。默认 1。'},
                'limit':{'type':'number','description':'最多返回的行数。默认 '+str(上限['行数'])+'。'},
            },
            'output':{
                'schema':{
                    'type':'object',
                    'additionalProperties':False,
                    'properties':{
                        'path':{'type':'string','required':True},
                        'offset':{'type':'integer','required':True},
                        'lines':{
                            'type':'array',
                            'required':True,
                            'items':{
                                'type':'object',
                                'additionalProperties':False,
                                'properties':{
                                    'number':{'type':'integer','required':True},
                                    'text':{'type':'string','required':True},
                                },
                            },
                        },
                        'totalLines':{'type':'integer','required':True},
                    },
                },
                'render':渲染,
                'presentationMeta':呈现元数据,
            },
            'isConcurrencySafe':并发安全,
            'execute':执行,
            'presentResult':呈现结果,
            'presentCall':呈现调用,
        }))
