'面向模型的整文件写入'
from __future__ import annotations
from typing import TYPE_CHECKING as 仅类型检查
from dataclasses import dataclass as 数据类
from ...内核.工具 import 工具定义工具
from .差异 import 差异计算工具,差异元数据工具
from ..文件系统 import 文件系统错误,存在观察载荷
from .异常 import 工具文件系统错误,失败收成工具
from .会话工作目录 import 会话目录工具
if 仅类型检查:
    from ...依赖.cordis import 上下文
    from ...内核.工具 import 工具执行
    from .沙箱 import 文件系统沙箱控制器

@数据类(frozen=True)
class 写输入:
    '写工具收成的路径与全文'
    路径:str
    内容:str

写提示文本前缀='用 write 覆盖已有文件之前先读取它（默认的 fs-observation-policy 要求如此）'

class 写参数解析器:
    '把模型给的写参数收成写输入'

    @staticmethod
    def 解析写参数(参数:dict)->写输入:
        'schema 管不了的约束只有非空白 file_path；空 content 合法'
        if len(参数['file_path'].strip())==0:
            raise 工具文件系统错误('file_path 必须是非空字符串')
        return 写输入(参数['file_path'],参数['content'])

class 写输出格式化工具:
    '面向模型的写入确认信封'

    @staticmethod
    def 格式化写输出(展示路径:str,结果:dict)->str:
        '面向模型的确认文本，不含文件内容'
        动词='已创建文件' if 结果['operation']=='create' else '已更新文件'
        return '<path>'+展示路径+'</path>\n<type>file</type>\n<content>\n'+动词+'\n</content>'

class 写工具:
    '登记 write 工具：参数解析、执行、模型可见信封与 diff 卡片'

    @staticmethod
    def 应用写工具(上下文:上下文,沙箱:文件系统沙箱控制器,启用:bool=True,存在编辑:bool=True):
        '注册 write 工具及其系统提示词指引；禁用时仍登记并返回明确错误'
        def 段落文本(上下文元:dict)->str:
            '本作用域无 write 或已禁用则空；有 edit 且启用时补定向修改指引'
            作用域=上下文元['scope'] if 'scope' in 上下文元 else None
            if not 启用 or 上下文.tools.获取('write',作用域) is None:
                return ''
            提示文=写提示文本前缀
            if 存在编辑 and 上下文.tools.获取('edit',作用域) is not None:
                提示文+='，定向修改请优先使用 edit'
            return 提示文+'.'
        上下文.systemPrompt.段落({
            'name':'tool:write',
            'order':上下文.systemPrompt.获取段落顺序('TOOL_WRITE'),#中央段落顺序
            'text':段落文本,
        })
        参数表={
            'file_path':{'type':'string','required':True,'description':'要写入的路径，由文件系统后端解析。请在参数中把 `file_path` 写在 `content` 之前。'},
            'content':{'type':'string','required':True,'description':'要写入的完整 UTF-8 文本。'},
        }
        if len(沙箱.升级模式)>0:#隔离后端才展开升级字段
            参数表.update(沙箱.模式字段())
        def 渲染(参数:dict,结果值:dict)->list:
            '模型可见确认信封'
            return [{'type':'text','text':写输出格式化工具.格式化写输出(结果值['path'],结果值)}]
        def 呈现元数据(参数:dict,结果值:dict)->dict:
            '没有 before 时不产 hunk'
            if 'before' not in 结果值 or 结果值['before'] is None:
                差异列表=[]
            else:
                差异列表=[差异项.转字典() for 差异项 in 差异计算工具.计算块差异(结果值['path'],结果值['before'],结果值['after'])]#写进结果 meta 时按原键
            return {'operation':结果值['operation'],'path':结果值['path'],'diffs':差异列表}
        def 无条件意图(*_位置参数:object):
            '没有观察策略时返回 None，按无条件写入'
            return None
        def 执行(参数:dict,执行上下文:工具执行)->dict:
            try:
                if not 启用:
                    raise 工具文件系统错误('write 工具已被禁用')
                输入=写参数解析器.解析写参数(参数)
                沙箱政策=沙箱.解析政策('write',参数,执行上下文)
                目标=上下文.fs.解析(输入.路径,会话目录工具.会话解析选项(上下文,执行上下文))
                意图=上下文.链式拦截('fs/write-intent',目标,执行上下文,无条件意图)
                try:
                    结局=上下文.fs.写文本(目标,输入.内容,意图,沙箱政策)
                except Exception as 错误:
                    补救后=失败收成工具.补救文件系统错误(沙箱.映射错误(错误,沙箱政策),目标.展示路径)
                    if 补救后 is 错误:
                        raise
                    raise 补救后
                上下文.广播('fs/observed',目标,存在观察载荷(结局.版本),执行上下文)
                return {
                    'path':上下文.fs.进程路径(目标),
                    'operation':结局.操作,
                    'before':结局.之前,
                    'after':结局.之后,
                }
            except (文件系统错误,工具文件系统错误) as 错误:
                失败收成工具.收成工具失败(错误)
        def 呈现调用(参数:dict)->dict:
            '调用时的 diff 卡片。还没有旧内容，oldText 为 None 表示覆盖'
            return {
                'card':'diff',
                'title':'写入 '+参数['file_path'],
                'diffs':[{'path':参数['file_path'],'oldText':None,'newText':参数['content']}],
                'locations':[{'path':参数['file_path']}],
            }
        def 呈现结果(参数:dict,结果:dict)->dict|None:
            '错误时不展示。没有 hunk 或元数据畸形时，回退成调用参数里的全文'
            if 'isError' in 结果 and 结果['isError']:
                return None
            元数据=结果['meta'] if 'meta' in 结果 else None
            差异列表=差异元数据工具.从元数据获取差异(元数据)
            if 差异列表 is None:
                记下的路径=差异元数据工具.从元数据获取路径(元数据)
                差异列表=[{'path':参数['file_path'] if 记下的路径 is None else 记下的路径,'oldText':None,'newText':参数['content']}]
            return {'card':'diff','title':'写入 '+参数['file_path'],'diffs':差异列表}
        #before 允许 null：创建或超限时没有基准文本
        上下文.tools.登记(工具定义工具.定义工具({
            'name':'write',
            'description':'创建或整文件替换一个 UTF-8 文本文件。',
            'parameters':参数表,
            'output':{
                'schema':{
                    'type':'object',
                    'additionalProperties':False,
                    'properties':{
                        'path':{'type':'string','required':True},
                        'operation':{'type':'string','required':True,'enum':['create','update']},
                        'before':{
                            'required':True,
                            'oneOf':[
                                {'type':'string'},
                                {'type':'null'},
                            ],
                        },
                        'after':{'type':'string','required':True},
                    },
                },
                'render':渲染,
                'presentationMeta':呈现元数据,
            },
            'execute':执行,
            'presentCall':呈现调用,
            'presentResult':呈现结果,
        }))
