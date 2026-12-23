'面向模型的字面量编辑，默认要求唯一匹配'
from __future__ import annotations
from typing import TYPE_CHECKING as 仅类型检查
from dataclasses import dataclass as 数据类
from ...内核.工具 import 工具定义工具
from .差异 import 差异计算工具,差异元数据工具
from ..文件系统 import 文件系统错误,存在观察载荷,编辑请求
from .异常 import 工具文件系统错误,失败收成工具
from .会话工作目录 import 会话目录工具
if 仅类型检查:
    from ...依赖.cordis import 上下文
    from ...内核.工具 import 工具执行
    from .沙箱 import 文件系统沙箱控制器

@数据类(frozen=True)
class 编辑输入:
    '编辑工具收成的路径与字面量'
    路径:str
    旧字面量:str
    新字面量:str
    替换全部:bool

    def 转编辑请求(自身)->编辑请求:
        '收成文件系统服务的编辑请求'
        return 编辑请求(自身.旧字面量,自身.新字面量,自身.替换全部)

编辑提示文本='先读取文件再编辑（默认的 fs-observation-policy 要求如此），除非你在本会话中刚刚创建或编辑过它。'

class 编辑参数解析器:
    '把模型给的编辑参数收成编辑输入'

    @staticmethod
    def 解析编辑参数(参数:dict)->编辑输入:
        '校验 schema 表达不了的约束：file_path 非空白，old_string 非空，且与 new_string 不同'
        if len(参数['file_path'].strip())==0:
            raise 工具文件系统错误('file_path 必须是非空字符串')
        if len(参数['old_string'])==0:
            raise 工具文件系统错误('old_string 必须是非空字符串')
        if 参数['old_string']==参数['new_string']:
            raise 工具文件系统错误('old_string 与 new_string 必须不同')
        替换全部=参数['replace_all'] if 'replace_all' in 参数 else False
        if 替换全部 is None:#显式null当缺省
            替换全部=False
        return 编辑输入(
            参数['file_path'],
            参数['old_string'],
            参数['new_string'],
            替换全部,
        )

class 编辑输出格式化工具:
    '面向模型的编辑确认句'

    @staticmethod
    def 格式化编辑输出(展示路径:str,替换全部:bool)->str:
        '成功消息用 Claude 风格的面向模型句子'
        if 替换全部:
            return '文件 '+展示路径+' 已更新。所有匹配处都已成功替换。'
        return '文件 '+展示路径+' 已成功更新。'

class 编辑工具:
    '登记 edit 工具：参数解析、执行、模型可见确认句与 diff 卡片'

    @staticmethod
    def 应用编辑工具(上下文:上下文,沙箱:文件系统沙箱控制器,启用:bool=True):
        '注册 edit 工具及其系统提示词指引；禁用时仍登记并返回明确错误'
        def 段落文本(上下文元:dict)->str:
            '本作用域无 edit 或已禁用则空'
            作用域=上下文元['scope'] if 'scope' in 上下文元 else None
            if not 启用 or 上下文.tools.获取('edit',作用域) is None:
                return ''
            return 编辑提示文本
        上下文.systemPrompt.段落({
            'name':'tool:edit',
            'order':上下文.systemPrompt.获取段落顺序('TOOL_EDIT'),#中央段落顺序
            'text':段落文本,
        })
        参数表={
            'file_path':{'type':'string','required':True,'description':'要编辑的路径，由文件系统后端解析。请在参数中把 `file_path` 写在 `old_string` 和 `new_string` 之前。'},
            'old_string':{'type':'string','required':True,'description':'要替换的字面文本。'},
            'new_string':{'type':'string','required':True,'description':'替换后的字面文本。用空字符串删除匹配内容。'},
            'replace_all':{'type':'boolean','description':'是否替换全部匹配。默认 false；为 false 时 old_string 必须恰好出现一次。'},
        }
        if len(沙箱.升级模式)>0:#隔离后端才展开升级字段
            参数表.update(沙箱.模式字段())
        def 渲染(参数:dict,结果值:dict)->list:
            '模型可见确认句'
            替换全部=参数['replace_all'] if 'replace_all' in 参数 else False
            if 替换全部 is None:#显式null当缺省
                替换全部=False
            return [{'type':'text','text':编辑输出格式化工具.格式化编辑输出(结果值['path'],替换全部)}]
        def 呈现元数据(参数:dict,结果值:dict)->dict:
            '结果呈现用的 diff meta'
            差异列表=[差异项.转字典() for 差异项 in 差异计算工具.计算块差异(结果值['path'],结果值['before'],结果值['after'])]#写进结果 meta 时按原键
            return {'path':结果值['path'],'diffs':差异列表}
        def 无条件意图(*_位置参数:object):
            '没有观察策略时返回 None，编辑当前内容'
            return None
        def 执行(参数:dict,执行上下文:工具执行)->dict:
            try:
                if not 启用:
                    raise 工具文件系统错误('edit 工具已被禁用')
                输入=编辑参数解析器.解析编辑参数(参数)
                沙箱政策=沙箱.解析政策('edit',参数,执行上下文)
                目标=上下文.fs.解析(输入.路径,会话目录工具.会话解析选项(上下文,执行上下文))
                try:
                    意图=上下文.链式拦截('fs/edit-intent',目标,执行上下文,无条件意图)
                    结局=上下文.fs.编辑文本(目标,输入.转编辑请求(),意图,沙箱政策)
                except Exception as 错误:
                    补救后=失败收成工具.补救文件系统错误(沙箱.映射错误(错误,沙箱政策),目标.展示路径)
                    if 补救后 is 错误:
                        raise
                    raise 补救后
                上下文.广播('fs/observed',目标,存在观察载荷(结局.版本),执行上下文)
                return {
                    'path':上下文.fs.进程路径(目标),
                    'before':结局.之前,
                    'after':结局.之后,
                }
            except (文件系统错误,工具文件系统错误) as 错误:
                失败收成工具.收成工具失败(错误)
        def 呈现调用(参数:dict)->dict:
            '调用时的 diff 卡片。空 old_string 映射为 None'
            旧字面量=参数['old_string']
            return {
                'card':'diff',
                'title':'编辑 '+参数['file_path'],
                'diffs':[{'path':参数['file_path'],'oldText':旧字面量 if len(旧字面量)>0 else None,'newText':参数['new_string']}],
                'locations':[{'path':参数['file_path']}],
            }
        def 呈现结果(参数:dict,结果:dict)->dict|None:
            '错误或畸形回放走通用渲染；否则用已应用的 diff 元数据'
            if 'isError' in 结果 and 结果['isError']:
                return None
            差异列表=差异元数据工具.从元数据获取差异(结果['meta'] if 'meta' in 结果 else None)
            if 差异列表 is None:
                return None
            return {'card':'diff','title':'编辑 '+参数['file_path'],'diffs':差异列表}
        #output.render 给模型，presentCall 与 presentResult 给 diff 卡片
        上下文.tools.登记(工具定义工具.定义工具({
            'name':'edit',
            'description':'通过替换字面文本来编辑已有的 UTF-8 文本文件。',
            'parameters':参数表,
            'output':{
                'schema':{
                    'type':'object',
                    'additionalProperties':False,
                    'properties':{
                        'path':{'type':'string','required':True},
                        'before':{'type':'string','required':True},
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
