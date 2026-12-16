'面向模型的整文件写入'
from dataclasses import dataclass as 数据类
from ...内核.工具 import 定义工具
from .差异 import 计算块差异,从元数据获取差异,从元数据获取路径
from ..文件系统 import 文件系统错误
from .异常 import 补救文件系统错误,工具文件系统错误,收成工具失败
from .会话工作目录 import 会话解析选项

@数据类(frozen=True)
class 写输入:
    '写工具收成的路径与全文'
    路径:str
    内容:str

写提示文本前缀='用 write 覆盖已有文件之前先读取它（默认的 fs-observation-policy 要求如此）'
def 解析写参数(参数):
    'schema 管不了的约束只有非空白 file_path；空 content 合法。'
    if len(参数['file_path'].strip())==0:
        raise 工具文件系统错误('file_path 必须是非空字符串')
    return 写输入(参数['file_path'],参数['content'])

def 格式化写输出(展示路径,结果):
    '面向模型的确认文本，不含文件内容。'
    动词='已创建文件' if 结果['operation']=='create' else '已更新文件'
    return '<path>'+展示路径+'</path>\n<type>file</type>\n<content>\n'+动词+'\n</content>'

def 应用写工具(上下文,沙箱,启用=True,存在编辑=True):
    '注册 write 工具及其系统提示词指引；禁用时仍登记并返回明确错误'
    def 段落文本(上下文元):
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
    def 渲染(参数,结果值):
        '模型可见确认信封'
        return [{'type':'text','text':格式化写输出(结果值['path'],结果值)}]
    def 呈现元数据(参数,结果值):
        '没有 before 时不产 hunk。'
        if 'before' not in 结果值 or 结果值['before'] is None:
            差异列表=[]
        else:
            差异列表=[{'path':差异项.路径,'oldText':差异项.旧文本,'newText':差异项.新文本} for 差异项 in 计算块差异(结果值['path'],结果值['before'],结果值['after'])]#写进结果 meta 时按原键
        return {'operation':结果值['operation'],'path':结果值['path'],'diffs':差异列表}
    def 无条件意图(*_位置参数):
        '没有观察策略时返回 None，按无条件写入。'
        return None
    def 执行(参数,执行上下文):
        try:
            if not 启用:
                raise 工具文件系统错误('write 工具已被禁用')
            输入=解析写参数(参数)
            沙箱政策=沙箱.解析政策('write',参数,执行上下文)
            目标=上下文.fs.解析(输入.路径,会话解析选项(上下文,执行上下文))
            意图=上下文.链式拦截('fs/write-intent',目标,执行上下文,无条件意图)
            try:
                结局=上下文.fs.写文本(目标,输入.内容,意图,沙箱政策)
            except Exception as 错误:
                补救后=补救文件系统错误(沙箱.映射错误(错误,沙箱政策),目标['displayPath'])
                if 补救后 is 错误:
                    raise
                raise 补救后
            结果={字段名:字段值 for 字段名,字段值 in 结局.items() if 字段名!='version'}#结果不含版本
            上下文.广播('fs/observed',目标,{'kind':'present','version':结局['version']},执行上下文)
            返回={'path':上下文.fs.进程路径(目标)}
            返回.update(结果)#其余结果字段；若自带 path 则覆盖
            return 返回
        except (文件系统错误,工具文件系统错误) as 错误:
            收成工具失败(错误)
    def 呈现调用(参数):
        '调用时的 diff 卡片。还没有旧内容，oldText 为 None 表示覆盖。'
        return {
            'card':'diff',
            'title':'写入 '+参数['file_path'],
            'diffs':[{'path':参数['file_path'],'oldText':None,'newText':参数['content']}],
            'locations':[{'path':参数['file_path']}],
        }
    def 呈现结果(参数,结果):
        '错误时不展示。没有 hunk 或元数据畸形时，回退成调用参数里的全文。'
        if 'isError' in 结果 and 结果['isError']:
            return None
        元数据=结果['meta'] if 'meta' in 结果 else None
        差异列表=从元数据获取差异(元数据)
        if 差异列表 is None:
            记下的路径=从元数据获取路径(元数据)
            差异列表=[{'path':参数['file_path'] if 记下的路径 is None else 记下的路径,'oldText':None,'newText':参数['content']}]
        return {'card':'diff','title':'写入 '+参数['file_path'],'diffs':差异列表}
    #before 允许 null：创建或超限时没有基准文本
    上下文.tools.登记(定义工具({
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
