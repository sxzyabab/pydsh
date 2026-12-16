'作用域工具：在所属会话中声明文件系统交付'
from ...依赖.schemastery import 数字字段
from ...内核.工具 import 定义工具
from ...文件系统.文件系统 import 文件系统错误,路径不存在
from .类型 import 呈现文件字段#再导出类型面
from .异常 import 呈现错误,收成呈现失败

__all__=['呈现工具插件','配置','呈现文件字段','呈现错误']

配置={
    'maxFiles':数字字段(默认值=8),#每次调用最大文件数
}

class 呈现工具插件:
    '登记 present 工具；成功的 tools/result 追加 deliverables/presented'
    依赖=['tools','fs','sessionProjections','workingDirectory']
    Config=配置

    def __init__(自身,上下文,配置值=None):
        自身.上下文=上下文
        自身.配置值=配置值

    def 初始化(自身):
        上下文=自身.上下文
        配置值=自身.配置值
        #装载时就拒绝非正整数的 maxFiles
        最大文件=配置值['maxFiles']
        if isinstance(最大文件,bool) or not isinstance(最大文件,int) or 最大文件<1:
            raise 呈现错误('present 需要一个正整数 maxFiles')
        #执行上下文是字典，不能当弱引用键，所以按调用号暂存
        待定={}
        def 渲染(参数,值):
            '把结构化结果渲染成 Presented 路径行'
            行表=[]
            for 文件 in 值['files']:
                行表.append('Presented '+文件['path'])#英文摘要字面量
            return [{'type':'text','text':'\n'.join(行表)}]
        def 执行(参数,执行上下文):
            '校验普通文件后暂存，等 tools/result 成功再发表'
            try:
                #没有智能体或没有打开的轮次就拒绝
                智能体=执行上下文.智能体
                if 智能体 is None:
                    raise 呈现错误('present 需要一个智能体会话')
                边界=上下文.sessionProjections.状态(智能体.session,'turnBoundary')
                if 边界 is None or 边界['openTurnStartSeq'] is None:
                    raise 呈现错误('present 需要在一个打开的轮次内调用')

                #张数越界或没有工作区就拒绝
                文件参数=参数['files']
                if len(文件参数)==0 or len(文件参数)>最大文件:
                    raise 呈现错误(f'present 接受 1 到 {最大文件} 个文件')
                工作目录=上下文.workingDirectory.ensure(智能体)
                if 工作目录 is None:
                    raise 呈现错误('present 需要一个工作区')
                选项={'cwd':工作目录}

                #先看链接本身，再解析后确认是普通文件
                文件表=[]
                for 文件 in 文件参数:
                    路径=文件['path']
                    if len(路径.strip())==0:
                        raise 呈现错误('present 需要非空的文件路径')
                    条目=上下文.fs.链接状态(路径,{'cwd':工作目录})#不跟随末段链接
                    if 条目 is not None and 条目['type']!='file':
                        raise 呈现错误(f'无法呈现 {路径}: 不是普通文件')
                    目标=上下文.fs.解析(路径,选项)
                    信息=上下文.fs.状态(目标)
                    if 信息 is None:
                        raise 路径不存在(
                            f'无法呈现 {路径}: 文件不存在。请核对路径，必要时先创建文件再重试。')
                    if 信息['type']!='file':
                        raise 呈现错误(f'无法呈现 {路径}: 不是普通文件')
                    声明={'path':路径}
                    if 'description' in 文件:
                        声明['description']=文件['description']
                    文件表.append(声明)

                #调用还没结束，先按调用号放下声明
                调用号=执行上下文.调用号
                待定[调用号]={'session':智能体.session,'turn':边界['lastTurn'],'files':文件表}
                return {'turn':边界['lastTurn'],'files':文件表}
            except (文件系统错误,呈现错误) as 错误:
                收成呈现失败(错误)
        def 工具结果(派发对象,执行上下文,结果):
            '成功的最终结果才追加 deliverables/presented'
            交付=待定.pop(执行上下文.调用号,None)
            if 交付 is None or 结果['isError']:
                return
            交付['session'].追加('deliverables/presented',{
                'turn':交付['turn'],
                'callId':执行上下文.调用号,
                'files':交付['files'],
            })
        #登记 present，并在 tools/result 上发表暂存的交付
        呈现工具=定义工具({
            'name':'present',
            'description':(#面向模型描述，字面量不译
                '把可通过会话文件系统访问的、已选定的现有文件声明为最终交付物。'
                +'当用户需要单独的文件交付物时使用 present，尤其是 Office 文档、电子表格和幻灯片。'
                +'若在最终回复中展示结果已经足够，就优先那样做；创建或编辑文件本身并不要求 present。'
                +'通常选择最重要的 1-2 个交付物；需要时可以更多，但单次 present 调用最多 4 个文件。'
                +'文件必须已经存在。用户打开的是当前源文件；其内容不会被复制或保留。'
            ),
            'parameters':{
                'files':{
                    'type':'array',
                    'required':True,
                    'items':{
                        'type':'object',
                        'additionalProperties':False,
                        'properties':{
                            'path':{'type':'string','required':True,'description':'已存在的普通文件路径。相对路径使用会话工作目录。'},
                            'description':{'type':'string','description':'给用户看的简短说明。'},
                        },
                    },
                },
            },
            'output':{
                'schema':{
                    'type':'object',
                    'additionalProperties':False,
                    'properties':{
                        'turn':{'type':'integer','required':True},
                        'files':{
                            'type':'array',
                            'required':True,
                            'items':{
                                'type':'object',
                                'additionalProperties':False,
                                'properties':{
                                    'path':{'type':'string','required':True},
                                    'description':{'type':'string'},
                                },
                            },
                        },
                    },
                },
                'render':渲染,
            },
            'execute':执行,
        })
        上下文.tools.登记(呈现工具)
        上下文.监听('tools/result',工具结果)

default=呈现工具插件
