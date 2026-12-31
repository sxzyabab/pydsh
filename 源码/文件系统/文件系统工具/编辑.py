'面向模型的字面量编辑，默认要求唯一匹配'
from __future__ import annotations
lazy from typing import TYPE_CHECKING as 仅类型检查,Annotated
lazy from dataclasses import dataclass as 数据类
lazy from ...内核.工具 import 线上键
lazy from .差异 import 差异计算工具,差异元数据工具
lazy from ..文件系统 import 文件系统错误,存在观察载荷,编辑请求
lazy from .异常 import 工具文件系统错误,失败收成工具
lazy from .会话工作目录 import 会话目录工具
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


@数据类(frozen=True)
class 编辑出参:
    'edit 的输出'
    路径:str
    之前:str
    之后:str

    def 转字典(自身)->dict:
        '写成线协议值'
        return {'path':自身.路径,'before':自身.之前,'after':自身.之后}


编辑提示文本='先读取文件再编辑（默认的 fs-observation-policy 要求如此），除非你在本会话中刚刚创建或编辑过它。'


class 编辑参数解析器:
    '把模型给的编辑参数收成编辑输入'

    @staticmethod
    def 解析编辑参数(路径:str,旧字面量:str,新字面量:str,替换全部:bool|None)->编辑输入:
        '校验类型声明表达不了的约束：路径非空白，旧字面量非空，且与新字面量不同'
        if len(路径.strip())==0:
            raise 工具文件系统错误('file_path 必须是非空字符串')
        if len(旧字面量)==0:
            raise 工具文件系统错误('old_string 必须是非空字符串')
        if 旧字面量==新字面量:
            raise 工具文件系统错误('old_string 与 new_string 必须不同')
        return 编辑输入(路径,旧字面量,新字面量,替换全部 is True)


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
        上下文.systemPrompt.段落(
            'tool:edit',
            上下文.systemPrompt.获取段落顺序('TOOL_EDIT'),#中央段落顺序
            段落文本,
        )

        def 渲染(路径:str,旧字面量:str,新字面量:str,替换全部:bool|None,沙箱许可:str|None,理由:str|None,
                结果值:编辑出参)->list:
            '模型可见确认句'
            return [{'type':'text','text':编辑输出格式化工具.格式化编辑输出(结果值.路径,替换全部 is True)}]

        def 呈现元数据(路径:str,旧字面量:str,新字面量:str,结果值:编辑出参,
                      替换全部:bool|None=None,沙箱许可:str|None=None,理由:str|None=None)->dict:
            '结果呈现用的 diff meta'
            差异列表=[差异项.转字典() for 差异项 in 差异计算工具.计算块差异(结果值.路径,结果值.之前,结果值.之后)]#写进结果 meta 时按原键
            return {'path':结果值.路径,'diffs':差异列表}

        def 无条件意图(*_位置参数:object):
            '没有观察策略时返回 None，编辑当前内容'
            return None

        def 呈现调用(路径:str,旧字面量:str,新字面量:str,替换全部:bool|None=None,沙箱许可:str|None=None,理由:str|None=None)->dict:
            '调用时的 diff 卡片。空 old_string 映射为 None'
            return {
                'card':'diff',
                'title':'编辑 '+路径,
                'diffs':[{'path':路径,'oldText':旧字面量 if len(旧字面量)>0 else None,'newText':新字面量}],
                'locations':[{'path':路径}],
            }

        def 呈现结果(路径:str,旧字面量:str,新字面量:str,结果:dict,替换全部:bool|None=None,沙箱许可:str|None=None,理由:str|None=None)->dict|None:
            '错误或畸形回放走通用渲染；否则用已应用的 diff 元数据'
            if 'isError' in 结果 and 结果['isError']:
                return None
            差异列表=差异元数据工具.从元数据获取差异(结果['meta'] if 'meta' in 结果 else None)
            if 差异列表 is None:
                return None
            return {'card':'diff','title':'编辑 '+路径,'diffs':差异列表}

        @上下文.tools.登记(名称='edit',呈现元数据=呈现元数据,呈现调用=呈现调用,呈现结果=呈现结果)
        def 编辑(
            路径:Annotated[str,线上键('file_path'),'要编辑的路径，由文件系统后端解析。请在参数中把 `file_path` 写在 `old_string` 和 `new_string` 之前。'],
            旧字面量:Annotated[str,线上键('old_string'),'要替换的字面文本。'],
            新字面量:Annotated[str,线上键('new_string'),'替换后的字面文本。用空字符串删除匹配内容。'],
            替换全部:Annotated[bool|None,线上键('replace_all'),'是否替换全部匹配。默认 false；为 false 时 old_string 必须恰好出现一次。']=None,
            沙箱许可:Annotated[str|None,线上键('sandbox_permissions'),'对沙箱刚刚拒绝的那一次操作做一次性重试时，应使用的最窄更宽沙箱模式；重试前会请求用户批准。']=None,
            理由:Annotated[str|None,线上键('justification'),'与 sandbox_permissions 一起必填：用一句话向用户说明为什么这一次文件操作需要更宽的访问。请使用用户当前请求所用的语言。']=None,
            *,
            执行:工具执行,
        )->编辑出参:
            '按 old_string 替换字面文本'
            if not 启用:
                raise 工具文件系统错误('edit 工具已被禁用')
            输入=编辑参数解析器.解析编辑参数(路径,旧字面量,新字面量,替换全部)
            沙箱政策=沙箱.解析政策('edit',沙箱许可,理由,执行)
            目标=上下文.fs.解析(输入.路径,会话目录工具.会话解析选项(上下文,执行))
            try:
                意图=上下文.链式拦截('fs/edit-intent',目标,执行,无条件意图)
                结局=上下文.fs.编辑文本(目标,输入.转编辑请求(),意图,沙箱政策)
            except Exception as 错误:
                补救后=失败收成工具.补救文件系统错误(沙箱.映射错误(错误,沙箱政策),目标.展示路径)
                if 补救后 is 错误:
                    raise
                raise 补救后
            上下文.广播('fs/observed',目标,存在观察载荷(结局.版本),执行)
            return 编辑出参(上下文.fs.进程路径(目标),结局.之前,结局.之后)

        return 编辑
