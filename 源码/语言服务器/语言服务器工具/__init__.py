'面向模型的 `lsp` 工具，叠在 `ctx.lsp` 之上'
from ...依赖.schemastery import 自然数字段
from ...内核.工具 import 定义工具
from ...模型后端.llm import harness错误
from ...工具.超时 import 定时器延迟上限毫秒
from ..语言服务器 import 语言服务器错误,语言服务器需要工作区,取失败码
from .呈现 import (
    默认最大位置数,默认最大结果字符数,语言服务器操作列表,
    解析语言服务器参数,格式化位置列表,格式化悬停,呈现语言服务器调用,渲染uri,
)

class 语言服务器工具失败(harness错误):
    '语言服务器失败在工具结果上的投影。name 保持 LspError'
    def __init__(自身,消息,码):
        '码来自领域类型'
        super().__init__(消息,码)
        自身.name='LspError'

def 收成语言服务器失败(错误):
    '执行函数出口'
    if isinstance(错误,语言服务器错误):
        raise 语言服务器工具失败(str(错误),取失败码(错误)) from 错误
    raise 错误

def 包成工具失败(函数):
    '登记工具时套上'
    def 执行(参数,执行上下文):
        '跑原来的执行函数，出口收成'
        try:
            return 函数(参数,执行上下文)
        except 语言服务器错误 as 错误:
            收成语言服务器失败(错误)
    return 执行

包名='@deepseek-ai/dsh-tool-lsp'
默认语言服务器工具超时毫秒=60000
语言服务器提示文本=('日常导航用 search/read。文本匹配含糊，或改动前需要精确的定义、实现或引用时，使用 lsp。'
    +'位置是光标处从 1 起算的行和字符（UTF-16）；不在符号上的位置可能没有结果。findReferences 始终包含声明。')
配置={
    'maxLocations':自然数字段(最小=1,默认值=默认最大位置数),
    'maxResultChars':自然数字段(最小=1,默认值=默认最大结果字符数),
    'timeoutMs':自然数字段(最小=1,最大=定时器延迟上限毫秒,默认值=默认语言服务器工具超时毫秒),
}

位置输出模式={#输出坐标是零基
    'type':'object',
    'additionalProperties':False,
    'properties':{
        'line':{'type':'integer','required':True},
        'character':{'type':'integer','required':True},
    },
}
范围输出模式={
    'type':'object',
    'additionalProperties':False,
    'properties':{
        'start':{**位置输出模式,'required':True},
        'end':{**位置输出模式,'required':True},
    },
}
语言服务器输出模式={
    'oneOf':[
        {
            'type':'object',
            'additionalProperties':False,
            'properties':{
                'kind':{'type':'string','required':True,'const':'locations'},
                'locations':{
                    'type':'array',
                    'required':True,
                    'items':{
                        'type':'object',
                        'additionalProperties':False,
                        'properties':{
                            'uri':{'type':'string','required':True},
                            'range':{**范围输出模式,'required':True},
                        },
                    },
                },
                'resolvedWorkspaceUri':{'type':'string','required':True},
            },
        },
        {
            'type':'object',
            'additionalProperties':False,
            'properties':{
                'kind':{'type':'string','required':True,'const':'hover'},
                'hover':{
                    'required':True,
                    'oneOf':[
                        {'type':'null'},
                        {
                            'type':'object',
                            'additionalProperties':False,
                            'properties':{
                                'contents':{'type':'string','required':True},
                                'range':范围输出模式,
                            },
                        },
                    ],
                },
            },
        },
    ],
}

__all__=[
    '包名','tool_lsp插件','配置','默认语言服务器工具超时毫秒','语言服务器提示文本',
]

def 断言正整数(名称,整数值):
    '配置入口正整数校验，排除布尔。加载期大声失败'
    if isinstance(整数值,bool) or isinstance(整数值,int) is False or 整数值<1:
        raise ValueError('tool-lsp：'+名称+' 必须是正整数')

def 断言定时器(名称,整数值):
    '拒绝会被定时器钳位的超时'
    if isinstance(整数值,bool) or isinstance(整数值,int) is False or 整数值<1 or 整数值>定时器延迟上限毫秒:
        raise ValueError('tool-lsp：'+名称+' 必须是不大于 '+str(定时器延迟上限毫秒)+' 的正整数')

class tool_lsp插件:
    '向工具注册表登记 `lsp`'
    依赖=['tools','lsp','systemPrompt','workingDirectory']
    Config=配置

    def __init__(自身,上下文,配置值=None):
        '记下上下文与原始配置'
        自身.上下文=上下文
        自身.配置值=配置值

    def 初始化(自身):
        上下文=自身.上下文
        配置值=自身.配置值
        if 配置值 is None:
            配置值={}
        #缺键用呈现模块的默认。布尔在下面的断言里拒绝
        工具配置={
            'maxLocations':配置值['maxLocations'] if 'maxLocations' in 配置值 else 默认最大位置数,
            'maxResultChars':配置值['maxResultChars'] if 'maxResultChars' in 配置值 else 默认最大结果字符数,
            'timeoutMs':配置值['timeoutMs'] if 'timeoutMs' in 配置值 else 默认语言服务器工具超时毫秒,
        }
        断言正整数('maxLocations',工具配置['maxLocations'])
        断言正整数('maxResultChars',工具配置['maxResultChars'])
        断言定时器('timeoutMs',工具配置['timeoutMs'])
        上下文.systemPrompt.段落({
            'name':'tool:lsp',
            'order':上下文.systemPrompt.获取段落顺序('TOOL_LSP'),#段落顺序在中央登记
            'text':语言服务器提示文本,
        })
        def 渲染(_参数,工具结果):
            '按 kind 选择格式化器。工具结果是这次调用返回的 dict'
            if 工具结果['kind']=='locations':
                return [{'type':'text','text':格式化位置列表(工具结果['locations'],工具结果['resolvedWorkspaceUri'],工具配置['maxLocations'],工具配置['maxResultChars'])}]
            if 工具结果['kind']=='hover':
                return [{'type':'text','text':格式化悬停(工具结果['hover'],工具配置['maxResultChars'])}]
            raise ValueError('工具结果种类不认识：'+repr(工具结果))
        def 拷贝位置(位置):
            '只保留线协议上的行与列'
            return {'line':位置['line'],'character':位置['character']}
        def 执行(参数,执行上下文):
            '要求会话工作区，并把一基坐标转成缝的零基坐标。参数与执行上下文是 dict'
            输入=解析语言服务器参数(参数)
            智能体=执行上下文.智能体
            if 智能体 is None:
                工作区根=None
            else:
                工作区根=上下文.workingDirectory.ensure(智能体)
            if 工作区根 is None:
                raise 语言服务器需要工作区('lsp 工具需要会话工作区的 cwd')
            结果=上下文.lsp.查询({
                'operation':输入['operation'],
                'filePath':输入['filePath'],
                'position':输入['position'],
                'workspaceRoot':工作区根,
            })
            #位置只留行列。悬停只留 contents，有 range 再带上
            if 结果['kind']=='locations':
                位置列表=[]
                for 位置 in 结果['locations']:
                    范围=位置['range']
                    位置列表.append({'uri':位置['uri'],'range':{'start':拷贝位置(范围['start']),'end':拷贝位置(范围['end'])}})
                return {
                    'kind':'locations',
                    'locations':位置列表,
                    'resolvedWorkspaceUri':结果['resolvedWorkspaceUri'],
                }
            if 结果['kind']!='hover':#封闭联合，没有第三种
                raise ValueError('工具结果种类不认识：'+repr(结果))
            悬停=结果['hover'] if 'hover' in 结果 else None
            if 悬停 is None:
                return {'kind':'hover','hover':None}
            输出={'kind':'hover','hover':{'contents':悬停['contents']}}
            if 'range' in 悬停 and 悬停['range'] is not None:
                范围=悬停['range']
                输出['hover']['range']={'start':拷贝位置(范围['start']),'end':拷贝位置(范围['end'])}
            return 输出
        工具=定义工具({
            'name':'lsp',
            'description':'向语言服务器查询精确的代码导航。operation 为 goToDefinition、findReferences、goToImplementation、hover 之一。line 和 character 是从 1 起算的 UTF-16 光标坐标。findReferences 包含声明。',
            'parameters':{
                'operation':{'type':'string','required':True,'enum':语言服务器操作列表,'description':'goToDefinition、findReferences、goToImplementation 或 hover。'},
                'file_path':{'type':'string','required':True,'description':'要查询的源文件，相对工作区或绝对路径。'},
                'line':{'type':'number','required':True,'description':'光标所在行，从 1 起算。'},
                'character':{'type':'number','required':True,'description':'光标所在列，从 1 起算的 UTF-16。'},
            },
            'output':{'schema':语言服务器输出模式,'render':渲染},
            'timeoutMs':工具配置['timeoutMs'],
            'execute':包成工具失败(执行),
            'presentCall':呈现语言服务器调用,
        })
        上下文.tools.登记(工具)

default=tool_lsp插件
