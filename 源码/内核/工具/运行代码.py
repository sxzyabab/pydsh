'''PTC 传输：模型只直接调用 run_code，子调用仍走工具运行时唯一的派发车道。

本文件不再自建车道、线程与回压队列：子派发交给 派发车道，
按到达序开始与提交，因此写进会话的 tool/ptc-dispatch-start 与 tool/ptc-dispatch
次序确定。
'''
import json,math
from dataclasses import dataclass as 数据类
from dataclasses import replace as 替换
from ...基础设施.通用工具 import 紧凑json编码
from ...模型后端.llm import 调用标识,创建用户消息
from ...沙盒.沙盒 import 批准升级,校验升级参数,升级目标
from ...工具.值 import 快照json值
from .工具定义 import 工具定义,参数模式规格转json模式,值模式规格转json模式
from .异常 import 代码模式错误,代码运行失败错误
from .派发车道 import 派发车道

__all__=(
    '运行代码名','sdk段顺序','代码sdk语言',
    '创建运行代码工具','代码运行失败错误',
    '代码模式错误','运行代码选项','已归一参数',
)#仅中文公开名

运行代码名='run_code'
sdk段顺序=5000#与系统提示词 TOOLS_SDK 同一序号
呈现缩进=2#模型可见 JSON 用两格缩进

@数据类(frozen=True)
class 运行代码选项:
    '构建 run_code 传输所需的全部能力回调。进程内传递，不出包'
    要求运行时:object
    窥探运行时:object
    窥探审批:object
    解析沙箱政策:object
    解析工作目录:object
    并行上限:object
    整形派发日志:object

@数据类(frozen=True)
class 已归一参数:
    '一次子调用参数的两份快照：派发给工具，另记一份给日志'
    派发:object
    日志:object

@数据类(frozen=True)
class 子调用登记:
    '一次 SDK 子派发记下的工具名与已记参数'
    名称:str
    已记:object

@数据类(frozen=True)
class 代码风味:
    '一种 run_code 语言的说明与代码参数文案'
    描述:str
    代码描述:str

typescript风味=代码风味(
    描述=(
        '针对可用工具执行一段 TypeScript 程序。需要两个必填'
        +'参数：`description`，对程序做什么的简短摘要，以及 `code`，'
        +'一个异步函数的函数体（仅可擦除语法；顶层 `await` 和 '
        +'`return` 可用）。按系统提示词里的声明，以 `await tools.name(args)` 调用工具。'
        +'只有你打印或返回的内容才是程序输出 —— 请自行筛选。带图片的'
        +'子工具结果会在运行结束后附上。'
    ),
    代码描述='程序：一个异步 TypeScript 函数的函数体。',
)
python风味=代码风味(
    描述=(
        '针对可用工具执行一段 Python 程序。需要两个必填'
        +'参数：`description`，对程序做什么的简短摘要，以及 `code`，'
        +'一个异步函数的函数体（顶层 `await` 和 `return` 可用）。按系统'
        +'提示词里的声明，以 `await tools.name(args)` 调用工具。用 '
        +'`print(...)` 和/或 `return <value>` 作为程序输出 —— 请自行筛选。带图片的'
        +'子工具结果会在运行结束后附上。'
    ),
    代码描述='程序：一个异步 Python 函数的函数体。',
)
运行代码风味={
    'typescript':typescript风味,
    'python':python风味,
}
运行代码描述参数文案=(
    '用主动语态写清这个程序做什么，'
    +'5-10 个词（显示在界面上）。参数里先给 `description`，再给 `code`。'
    +'示例："统计各包里的 TODO 标记"；'
    +'"读取失败的测试及其夹具"；"在每个 cordis.yml 里重命名配置键"。'
)
运行代码控件={
    'timeoutMs':{'type':'number','description':'正的耗时预算，单位毫秒，受部署上限约束。'},
    'sandbox_permissions':{'type':'string','enum':list(升级目标),'description':'这次完整程序执行需要的更宽沙箱模式；需要 justification 和批准。'},
    'justification':{'type':'string','description':'这次完整程序需要更宽访问的理由，会展示给用户批准。使用用户当前请求所用的语言。'},
}
升级指引文案=' 一次沙箱升级只批准这次完整程序执行一次。嵌套工具仍保留各自的政策与批准。只在有拒绝证据之后才请求更宽访问。更早的效果可能已经完成：显式重试前先检查它们。程序从不会自动重放。'

def 控制参数(运行时):
    '按运行时能力裁剪 timeoutMs 与沙箱升级字段'
    if 运行时 is None:
        return dict(运行代码控件)#没有运行时时给目录读者全套字段
    结果={}
    截止=运行时.超时()
    if 截止 is not None:
        超时=dict(运行代码控件['timeoutMs'])
        超时['description']='正的耗时预算，单位毫秒，含嵌套工具与批准等待。默认 '+str(截止['defaultMs'])+'；上限 '+str(截止['maxMs'])+'。零不会关闭截止。'
        结果['timeoutMs']=超时
    if 运行时.沙箱模式() is not None:
        结果['sandbox_permissions']=运行代码控件['sandbox_permissions']
        结果['justification']=运行代码控件['justification']
    return 结果

def 升级指引(运行时):
    '运行时有文件政策时返回升级指引，否则空串'
    if 运行时 is None:
        return ''
    if 运行时.沙箱模式() is None:
        return ''
    return 升级指引文案

def 解析风味(窥探运行时):
    '按已加载运行时的语言解析 run_code 风味'
    运行时=窥探运行时()
    if 运行时 is None:
        return typescript风味#运行时还没加载时按 TypeScript 呈现
    语言=运行时.语言()
    if 语言 not in 运行代码风味:
        已知=', '.join(紧凑json编码(名) for 名 in 运行代码风味.keys())
        raise 代码模式错误('PTC 运行时报告的语言 '+紧凑json编码(语言)+' 没有 run_code 风味；已登记的有 '+已知)
    return 运行代码风味[语言]

def json归一参数(值):
    '把一次绑定调用的参数快照成无损 JSON，再对这份已脱离值再快照一次'
    try:
        快照=快照json值(值)
    except ValueError as 错误:
        raise 代码模式错误('工具参数必须是无损 JSON：'+str(错误)) from None
    return 已归一参数(派发=快照,日志=快照json值(快照))#再快照一次，日志和派发互不影响

def 渲染json值(值):
    '把 JSON 兼容值渲染成两空格缩进的文本'
    try:
        return json.dumps(值,ensure_ascii=False,indent=呈现缩进,allow_nan=False)
    except (TypeError,ValueError) as 错误:
        raise 代码模式错误('程序返回值不能按 JSON 渲染：'+str(错误)) from None

def 渲染完成值(值):
    '把一次程序完成值渲染成面向模型的结果文本'
    if isinstance(值,str):
        return 值#字符串原样交回，不再套一层 JSON 引号
    return 渲染json值(值)

def 创建运行代码工具(注册表,选项):
    '构建 run_code 工具定义。说明与参数模式在读取时才生成，随运行时语言变化'
    已收=运行代码选项(
        要求运行时=选项['requireRuntime'],
        窥探运行时=选项['peekRuntime'],
        窥探审批=选项['peekApprover'],
        解析沙箱政策=选项['resolveSandboxPolicy'],
        解析工作目录=选项['resolveWorkingDirectory'],
        并行上限=选项['maxParallel'],
        整形派发日志=选项['shapeDispatchLog'],
    )

    # 说明和参数模式在读取时才生成，好跟着运行时语言变
    def 渲染运行代码输出(_参数,值):
        '渲染模型文本'
        return _渲染运行代码(值,已收.窥探运行时)

    def 跑传输(参数,执行):
        '跑程序'
        return 执行运行代码(注册表,已收.要求运行时,已收.窥探审批,已收.解析沙箱政策,已收.解析工作目录,已收.并行上限,已收.整形派发日志,参数,执行)

    def 呈现运行代码调用(参数):
        '待处理呈现'
        return {
            'card':'generic',
            'title':参数['description'],
            'kind':'execute',
            'rawInput':参数['code'],
        }

    def 读描述():
        '发出时读风味描述、执行说明与升级指引'
        运行时=已收.窥探运行时()
        说明=运行时.执行说明() if 运行时 is not None else ''
        文案=解析风味(已收.窥探运行时).描述
        if 说明:
            文案=文案+' '+说明
        if 运行时 is not None:
            文案=文案+' 每个程序都从会话的当前目录启动。正在运行的程序保持各自的初始目录。'
        return 文案+升级指引(运行时)

    def 读参数():
        '按当前风味重编译参数模式'
        规格={
            'description':{'type':'string','required':True,'description':运行代码描述参数文案},
            'code':{'type':'string','required':True,'description':解析风味(已收.窥探运行时).代码描述},
        }
        规格.update(控制参数(已收.窥探运行时()))
        return 参数模式规格转json模式(规格)

    # 输出模式是固定的；说明、参数和执行体都晚绑定
    输出模式=值模式规格转json模式({
        'type':'object',
        'additionalProperties':False,
        'properties':{
            'logs':{'type':'array','required':True,'items':{'type':'string'}},
            'result':{'type':'json'},
            'sandbox':{
                'type':'object',
                'additionalProperties':False,
                'properties':{
                    'mode':{'type':'string','required':True,'enum':['read-only','workspace-write','danger-full-access']},
                    'denied':{'type':'boolean','required':True},
                    'enforcement':{'type':'string','enum':['full','partial']},
                },
            },
        },
    })
    return 工具定义(
        名称=运行代码名,
        说明=读描述,
        参数模式=读参数,
        输出模式=输出模式,
        渲染=渲染运行代码输出,
        执行体=跑传输,
        呈现调用=呈现运行代码调用,
    )

def _渲染运行代码(值,窥探运行时):
    '渲染 run_code 规范输出'
    渲染='' if 'result' not in 值 else 渲染完成值(值['result'])
    段列表=[项 for 项 in ['\n'.join(值['logs']),渲染] if len(项)>0]
    沙箱=值.get('sandbox')
    if isinstance(沙箱,dict) and 沙箱.get('enforcement')=='partial':
        段列表.append('此宿主上的文件沙箱强制是部分的。')
    if isinstance(沙箱,dict) and 沙箱.get('denied'):
        段列表.append(str(沙箱.get('mode'))+' 文件沙箱拒绝了一次操作。'+升级指引(窥探运行时()))
    文本='\n'.join(段列表) if len(段列表)>0 else '(run_code 完成，没有输出)'
    return [{'type':'text','text':文本}]

def 执行运行代码(注册表,要求运行时,窥探审批,解析沙箱政策,解析工作目录,并行上限,整形派发日志,参数,执行):
    '跑一次 run_code 程序；子派发全部交给唯一的派发车道'
    # 空描述、不支持的超时和沙箱升级都在开跑前拒绝
    if len(参数['description'].strip())==0:
        raise 代码模式错误('run_code 的 description 不能为空')
    运行时=要求运行时()
    校验升级参数(参数.get('sandbox_permissions'),参数.get('justification'))
    if 参数.get('timeoutMs') is not None and 运行时.超时() is None:
        raise 代码模式错误('当前 PTC 运行时没有截止能力，不能传 timeoutMs')
    超时毫秒=参数.get('timeoutMs')
    if 超时毫秒 is not None:
        if isinstance(超时毫秒,bool) or (not isinstance(超时毫秒,(int,float))) or (not math.isfinite(超时毫秒)) or 超时毫秒<=0:
            raise 代码模式错误('timeoutMs 必须是正的有限数')
    站立政策=None if 运行时.沙箱模式() is None else 解析沙箱政策(执行)
    政策=站立政策
    if 参数.get('sandbox_permissions') is not None and 参数.get('justification') is not None:
        if 站立政策 is None:
            raise 代码模式错误('当前 PTC 运行时没有文件围栏，不能传 sandbox_permissions')
        批准模式=批准升级({
            'requestedMode':参数['sandbox_permissions'],
            'justification':参数['justification'],
            'effectiveMode':站立政策.模式,
            'subject':'program',
        },{
            'approver':窥探审批(),
            'agent':执行.智能体,
            'callId':执行.调用号,
            'toolName':运行代码名,
        })
        政策=替换(站立政策,模式=批准模式)
    工作目录=解析工作目录(执行)

    # 子调用表和车道回调。程序返回后，迟到的调用一律拒绝
    已结束=False#程序返回后不再开工
    结束说明=None
    def 标记程序已返回():
        '程序已经返回，只记一次'
        nonlocal 已结束,结束说明
        if 已结束:
            return
        结束说明='run_code settled'
        已结束=True
    def 本轮已结束():
        '程序是否已经返回'
        return 已结束

    子调用序号=0
    子调用表={}#子调用 id → 名称与该次的日志副本
    智能体=执行.智能体

    def 开始回调(执行输入):
        '写 tool/ptc-dispatch-start'
        if 智能体 is None:
            return
        登记=子调用表[执行输入['callId']]
        智能体.session.追加('tool/ptc-dispatch-start',{
            'rootCallId':执行.根调用号,
            'parentCallId':执行.调用号,
            'subCallId':执行输入['callId'],
            'name':登记.名称,
            'arguments':登记.已记,
        })

    def 完成回调(执行输入,线值):
        '写 tool/ptc-dispatch，并把图像、上下文与结束本轮渡给外层'
        # 有智能体时先把这次子派发写成 tool/ptc-dispatch
        if 智能体 is not None:
            登记=子调用表[执行输入['callId']]
            已记=整形派发日志({
                'exec':执行,
                'agent':智能体,
                'subCallId':执行输入['callId'],
                'name':登记.名称,
                'isError':线值['isError'],
                'content':线值['content'],
            })
            日志事件={
                'rootCallId':执行.根调用号,
                'parentCallId':执行.调用号,
                'subCallId':执行输入['callId'],
                'name':登记.名称,
                'arguments':登记.已记,
                'isError':线值['isError'],
                'content':已记,
            }
            失败=线值['error'] if 'error' in 线值 else None
            if isinstance(失败,dict) and 'info' in 失败:
                日志事件['error']=失败['info']#结构化错误身份
            if 线值.get('meta') is not None:
                日志事件['meta']=线值['meta']
            智能体.session.追加('tool/ptc-dispatch',日志事件)
        # 成功结果里的图像和附加上下文交给外层；concludesTurn 才结束本轮
        if not 线值['isError']:
            for 块 in 线值['content']:
                if 块.get('type')=='image':
                    执行.推迟上下文(创建用户消息({
                        'content':线值['content'],
                        'source':{'kind':'ptc-mode'},
                    }))
                    break#整段内容只附一次
        for 上下文块 in 线值['additionalContexts'] if 'additionalContexts' in 线值 else []:
            执行.推迟上下文(上下文块)
        if 线值.get('concludesTurn') is True:
            执行.终止本轮()#只有嵌套调用自己要求结束时才结束外层本轮

    车道=派发车道(注册表,并行上限,开始回调,完成回调)

    def 绑定(模式):
        '把一个可见工具绑成程序里可调用的函数'
        名称=模式['name']
        def 调用(原始参数):
            '一次 SDK 子派发'
            nonlocal 子调用序号
            if 本轮已结束():
                raise 代码模式错误('run_code 已经结束（'+str(结束说明)+'），不能再调用工具 '+名称)
            归一=json归一参数(原始参数)
            子调用序号+=1
            子调用号=调用标识(str(执行.调用号)+':ptc:'+str(子调用序号))
            子调用表[子调用号]=子调用登记(名称,归一.日志)
            输入={
                'callId':子调用号,
                'rootCallId':执行.根调用号,
                'name':名称,
                'schema':模式,#绑定期模式，不入日志
                'arguments':归一.派发,
                'parent':执行.令牌,
            }
            if 智能体 is not None:
                输入['agent']=智能体
            结局=车道.交件(输入,注册表.执行模式(输入)).result()
            if 本轮已结束():
                raise 代码模式错误('run_code 已经结束（'+str(结束说明)+'），工具 '+名称+' 的结果被丢弃')
            if 结局['isError']:
                raise 代码模式错误(结局['error']['message'])
            return 结局['value']
        return 调用

    # 除 run_code 自己以外的可见工具绑进程序，再交给运行时
    函数表={}
    for 模式项 in 注册表.诸模式(智能体):
        if 模式项['name']==运行代码名:
            continue#不绑定传输自身
        函数表[模式项['name']]=绑定(模式项)

    请求={
        'program':参数['code'],
        'bindings':[{
            'global':'tools',
            'functions':函数表,
            'errorClass':{'name':'ToolCallError','memberNameProperty':'toolName'},
        }],
    }
    if 工作目录 is not None:
        请求['cwd']=工作目录
    if 政策 is not None:
        请求['sandboxPolicy']=政策
    if 超时毫秒 is not None:
        请求['timeoutMs']=超时毫秒
    with 车道:
        try:
            运行结局=运行时.运行程序(运行时.解析执行(请求))
        finally:
            标记程序已返回()#先标记：程序返回之后车道上的迟到调用一律拒绝

    # 失败时把日志和沙箱状态拼进错误；成功只交回 logs、sandbox 和 result
    if 'error' in 运行结局 and 运行结局['error']:
        错误=运行结局['error']
        日志文本=('\n已捕获输出：\n'+'\n'.join(运行结局['logs'])) if len(运行结局['logs'])>0 else ''
        沙箱=运行结局['sandbox'] if 'sandbox' in 运行结局 else None
        if 沙箱 is None:
            沙箱文本=''
        else:
            强制=沙箱['enforcement'] if 'enforcement' in 沙箱 else None
            沙箱文本=('\n文件沙箱：'+沙箱['mode']
                +( '' if 强制 is None else '；强制程度：'+强制)
                +( '；操作被拒绝' if 沙箱.get('denied') else '')
                +'。')
        升级=升级指引(运行时) if 沙箱 is not None and 沙箱.get('denied') else ''
        raise 代码运行失败错误('run_code 程序执行失败（'+错误['kind']+'）：'+错误['message']+日志文本+沙箱文本+升级)
    成功={'logs':运行结局['logs']}
    if 运行结局.get('sandbox') is not None:
        成功['sandbox']=运行结局['sandbox']
    if 'value' in 运行结局:
        成功['result']=运行结局['value']
    return 成功

代码sdk语言=('typescript','python')
