'面向模型的字面量编辑，默认要求唯一匹配'
from dataclasses import dataclass as 数据类
from ...内核.工具 import 定义工具
from .差异 import 计算块差异,从元数据获取差异
from ..文件系统 import 文件系统错误
from .异常 import 补救文件系统错误,工具文件系统错误,收成工具失败
from .会话工作目录 import 会话解析选项

@数据类(frozen=True)
class 编辑输入:
    '编辑工具收成的路径与字面量'
    路径:str
    旧字面量:str
    新字面量:str
    替换全部:bool

编辑提示文本='先读取文件再编辑（默认的 fs-observation-policy 要求如此），除非你在本会话中刚刚创建或编辑过它。'
def 解析编辑参数(参数):
    '校验 schema 表达不了的约束：file_path 非空白，old_string 非空，且与 new_string 不同。'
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

def 格式化编辑输出(展示路径,替换全部):
    '成功消息用 Claude 风格的面向模型句子。'
    if 替换全部:
        return '文件 '+展示路径+' 已更新。所有匹配处都已成功替换。'
    return '文件 '+展示路径+' 已成功更新。'

def 应用编辑工具(上下文,沙箱,启用=True):
    '注册 edit 工具及其系统提示词指引；禁用时仍登记并返回明确错误'
    def 段落文本(上下文元):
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
    def 渲染(参数,结果值):
        '模型可见确认句'
        替换全部=参数['replace_all'] if 'replace_all' in 参数 else False
        if 替换全部 is None:#显式null当缺省
            替换全部=False
        return [{'type':'text','text':格式化编辑输出(结果值['path'],替换全部)}]
    def 呈现元数据(参数,结果值):
        '结果呈现用的 diff meta'
        差异列表=[{'path':差异项.路径,'oldText':差异项.旧文本,'newText':差异项.新文本} for 差异项 in 计算块差异(结果值['path'],结果值['before'],结果值['after'])]#写进结果 meta 时按原键
        return {'path':结果值['path'],'diffs':差异列表}
    def 无条件意图(*_位置参数):
        '没有观察策略时返回 None，编辑当前内容。'
        return None
    def 执行(参数,执行上下文):
        try:
            if not 启用:
                raise 工具文件系统错误('edit 工具已被禁用')
            输入=解析编辑参数(参数)
            沙箱政策=沙箱.解析政策('edit',参数,执行上下文)
            目标=上下文.fs.解析(输入.路径,会话解析选项(上下文,执行上下文))
            try:
                意图=上下文.链式拦截('fs/edit-intent',目标,执行上下文,无条件意图)
                结局=上下文.fs.编辑文本(
                    目标,
                    {'oldString':输入.旧字面量,'newString':输入.新字面量,'replaceAll':输入.替换全部},
                    意图,
                    沙箱政策,
                )
            except Exception as 错误:
                补救后=补救文件系统错误(沙箱.映射错误(错误,沙箱政策),目标['displayPath'])
                if 补救后 is 错误:
                    raise
                raise 补救后
            结果={键:值 for 键,值 in 结局.items() if 键!='version'}#结果不含版本
            上下文.广播('fs/observed',目标,{'kind':'present','version':结局['version']},执行上下文)
            返回={'path':上下文.fs.进程路径(目标)}
            返回.update(结果)#其余结果字段；若自带 path 则覆盖
            return 返回
        except (文件系统错误,工具文件系统错误) as 错误:
            收成工具失败(错误)
    def 呈现调用(参数):
        '调用时的 diff 卡片。空 old_string 映射为 None。'
        旧字面量=参数['old_string']
        return {
            'card':'diff',
            'title':'编辑 '+参数['file_path'],
            'diffs':[{'path':参数['file_path'],'oldText':旧字面量 if len(旧字面量)>0 else None,'newText':参数['new_string']}],
            'locations':[{'path':参数['file_path']}],
        }
    def 呈现结果(参数,结果):
        '错误或畸形回放走通用渲染；否则用已应用的 diff 元数据。'
        if 'isError' in 结果 and 结果['isError']:
            return None
        差异列表=从元数据获取差异(结果['meta'] if 'meta' in 结果 else None)
        if 差异列表 is None:
            return None
        return {'card':'diff','title':'编辑 '+参数['file_path'],'diffs':差异列表}
    #output.render 给模型，presentCall 与 presentResult 给 diff 卡片
    上下文.tools.登记(定义工具({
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
