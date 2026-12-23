'''PTC 传输：模型只直接调用 run_code，子调用仍走工具运行时唯一的派发车道。

本文件不再自建车道、线程与回压队列：子派发交给 派发车道，
按到达序开始与提交，因此写进会话的 tool/ptc-dispatch-start 与 tool/ptc-dispatch
次序确定。
'''
from __future__ import annotations
import json
from collections.abc import Callable as 可调用
from dataclasses import dataclass as 数据类
from dataclasses import replace as 替换
from typing import TYPE_CHECKING as 仅类型检查
from ...基础设施.通用工具 import 紧凑json编码,是否正有限数
from ...模型后端.llm import 标识构造工具,消息工具
from ...沙盒.沙盒 import 批准升级,校验升级参数,升级目标
from ...工具.值 import 快照json值
from .工具定义 import 工具定义,工具定义工具
from .异常 import 代码模式错误,代码运行失败错误
from .派发车道 import 派发车道
from ...ptc运行时.ptc运行时 import 运行请求,绑定命名空间,绑定错误类
if 仅类型检查:
    from .执行 import 工具执行
    from .工具运行时 import 工具运行时

__all__=(
    '运行代码名','sdk段顺序','代码sdk语言',
    '子派发执行器','代码运行失败错误',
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


class 运行代码风味工具:
    '按运行时能力解析 run_code 的风味、可传参数与升级指引'
    @staticmethod
    def 控制参数(运行时:object)->dict:
        '按运行时能力裁剪 timeoutMs 与沙箱升级字段'
        if 运行时 is None:
            return dict(运行代码控件)#没有运行时时给目录读者全套字段
        结果={}
        截止=运行时.超时()
        if 截止 is not None:
            超时=dict(运行代码控件['timeoutMs'])
            超时['description']=f'正的耗时预算，单位毫秒，含嵌套工具与批准等待。默认 {截止["defaultMs"]}；上限 {截止["maxMs"]}。零不会关闭截止。'
            结果['timeoutMs']=超时
        if 运行时.沙箱模式() is not None:
            结果['sandbox_permissions']=运行代码控件['sandbox_permissions']
            结果['justification']=运行代码控件['justification']
        return 结果

    @staticmethod
    def 升级指引(运行时:object)->str:
        '运行时有文件政策时返回升级指引，否则空串'
        if 运行时 is None:
            return ''
        if 运行时.沙箱模式() is None:
            return ''
        return 升级指引文案

    @staticmethod
    def 解析风味(窥探运行时:可调用)->代码风味:
        '按已加载运行时的语言解析 run_code 风味'
        运行时=窥探运行时()
        if 运行时 is None:
            return typescript风味#运行时还没加载时按 TypeScript 呈现
        语言=运行时.语言()
        if 语言 not in 运行代码风味:
            已知=', '.join(紧凑json编码(名) for 名 in 运行代码风味.keys())
            raise 代码模式错误('PTC 运行时报告的语言 '+紧凑json编码(语言)+' 没有 run_code 风味；已登记的有 '+已知)
        return 运行代码风味[语言]


class 程序输出渲染工具:
    '把一次程序完成值或子调用参数渲染成面向模型的文本'
    @staticmethod
    def 渲染json值(值:object)->str:
        '把 JSON 兼容值渲染成两空格缩进的文本'
        try:
            return json.dumps(值,ensure_ascii=False,indent=呈现缩进,allow_nan=False)
        except (TypeError,ValueError) as 错误:
            raise 代码模式错误(f'程序返回值不能按 JSON 渲染：{错误}') from None

    @classmethod
    def 渲染完成值(类,值:object)->str:
        '把一次程序完成值渲染成面向模型的结果文本'
        if isinstance(值,str):
            return 值#字符串原样交回，不再套一层 JSON 引号
        return 类.渲染json值(值)

    @classmethod
    def 渲染运行代码(类,值:dict,窥探运行时:可调用)->list:
        '渲染 run_code 规范输出'
        渲染='' if 'result' not in 值 else 类.渲染完成值(值['result'])
        段列表=[项 for 项 in ('\n'.join(值['logs']),渲染) if len(项)>0]
        沙箱=值.get('sandbox')
        if isinstance(沙箱,dict) and 沙箱.get('enforcement')=='partial':
            段列表.append('此宿主上的文件沙箱强制是部分的。')
        if isinstance(沙箱,dict) and 沙箱.get('denied'):
            段列表.append(str(沙箱.get('mode'))+' 文件沙箱拒绝了一次操作。'+运行代码风味工具.升级指引(窥探运行时()))
        文本='\n'.join(段列表) if len(段列表)>0 else '(run_code 完成，没有输出)'
        return [{'type':'text','text':文本}]

    @staticmethod
    def 归一参数(值:object)->已归一参数:
        '把一次绑定调用的参数快照成无损 JSON，再对这份已脱离值再快照一次'
        try:
            快照=快照json值(值)
        except ValueError as 错误:
            raise 代码模式错误(f'工具参数必须是无损 JSON：{错误}') from None
        return 已归一参数(派发=快照,日志=快照json值(快照))#再快照一次，日志和派发互不影响


class 子派发执行器:
    '跑一次 run_code 程序并结算全部子派发。注册表与能力回调在构造时定下'
    def __init__(自身,注册表:工具运行时,选项:运行代码选项):
        '记下注册表与已收的能力回调'
        自身.注册表=注册表
        自身.选项=选项

    def 执行(自身,参数:dict,执行:工具执行)->dict:
        '跑一次 run_code 程序；子派发全部交给唯一的派发车道'
        # 空描述、不支持的超时和沙箱升级都在开跑前拒绝
        if len(参数['description'].strip())==0:
            raise 代码模式错误('run_code 的 description 不能为空')
        运行时=自身.选项.要求运行时()
        校验升级参数(参数.get('sandbox_permissions'),参数.get('justification'))
        if 参数.get('timeoutMs') is not None and 运行时.超时() is None:
            raise 代码模式错误('当前 PTC 运行时没有截止能力，不能传 timeoutMs')
        超时毫秒=参数.get('timeoutMs')
        if 超时毫秒 is not None:
            if not 是否正有限数(超时毫秒):
                raise 代码模式错误('timeoutMs 必须是正的有限数')
        站立政策=None if 运行时.沙箱模式() is None else 自身.选项.解析沙箱政策(执行)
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
                'approver':自身.选项.窥探审批(),
                'agent':执行.智能体,
                'callId':执行.调用号,
                'toolName':运行代码名,
            })
            政策=替换(站立政策,模式=批准模式)
        工作目录=自身.选项.解析工作目录(执行)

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
        def 本轮已结束()->bool:
            '程序是否已经返回'
            return 已结束

        子调用序号=0
        子调用表={}#子调用 id → 名称与该次的日志副本
        智能体=执行.智能体

        def 开始回调(执行输入:dict):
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

        def 完成回调(执行输入:dict,线值:dict):
            '写 tool/ptc-dispatch，并把图像、上下文与结束本轮渡给外层'
            # 有智能体时先把这次子派发写成 tool/ptc-dispatch
            if 智能体 is not None:
                登记=子调用表[执行输入['callId']]
                已记=自身.选项.整形派发日志({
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
                        执行.推迟上下文(消息工具.创建用户消息({
                            'content':线值['content'],
                            'source':{'kind':'ptc-mode'},
                        }))
                        break#整段内容只附一次
            for 上下文块 in 线值['additionalContexts'] if 'additionalContexts' in 线值 else []:
                执行.推迟上下文(上下文块)
            if 线值.get('concludesTurn') is True:
                执行.终止本轮()#只有嵌套调用自己要求结束时才结束外层本轮

        车道=派发车道(自身.注册表,自身.选项.并行上限,开始回调,完成回调)

        def 绑定(模式:dict)->可调用:
            '把一个可见工具绑成程序里可调用的函数'
            名称=模式['name']
            def 调用(原始参数:object)->object:
                '一次 SDK 子派发'
                nonlocal 子调用序号
                if 本轮已结束():
                    raise 代码模式错误(f'run_code 已经结束（{结束说明}），不能再调用工具 {名称}')
                归一=程序输出渲染工具.归一参数(原始参数)
                子调用序号+=1
                子调用号=标识构造工具.调用标识(f'{执行.调用号}:ptc:{子调用序号}')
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
                结局=车道.交件(输入,自身.注册表.执行模式(输入)).result()
                if 本轮已结束():
                    raise 代码模式错误(f'run_code 已经结束（{结束说明}），工具 {名称} 的结果被丢弃')
                if 结局['isError']:
                    raise 代码模式错误(结局['error']['message'])
                return 结局['value']
            return 调用

        # 除 run_code 自己以外的可见工具绑进程序，再交给运行时
        函数表={}
        for 模式项 in 自身.注册表.诸模式(智能体):
            if 模式项['name']==运行代码名:
                continue#不绑定传输自身
            函数表[模式项['name']]=绑定(模式项)

        请求=运行请求(
            参数['code'],
            (绑定命名空间(
                'tools',tuple(函数表.items()),
                绑定错误类('ToolCallError','toolName'),
            ),),
            工作目录,超时毫秒,政策,
        )
        with 车道:
            try:
                运行结局=运行时.运行程序(运行时.解析执行(请求))
            finally:
                标记程序已返回()#先标记：程序返回之后车道上的迟到调用一律拒绝

        # 失败时把日志和沙箱状态拼进错误；成功只交回 logs、sandbox 和 result
        if 运行结局.错误 is not None:
            错误=运行结局.错误
            日志文本=('\n已捕获输出：\n'+'\n'.join(运行结局.输出)) if len(运行结局.输出)>0 else ''
            沙箱=运行结局.沙箱
            if 沙箱 is None:
                沙箱文本=''
            else:
                强制文本='' if 沙箱.执行力度 is None else f'；强制程度：{沙箱.执行力度}'
                拒绝文本='；操作被拒绝' if 沙箱.已拒绝 else ''
                沙箱文本=f'\n文件沙箱：{沙箱.模式}{强制文本}{拒绝文本}。'
            升级=运行代码风味工具.升级指引(运行时) if 沙箱 is not None and 沙箱.已拒绝 else ''
            raise 代码运行失败错误(f'run_code 程序执行失败（{错误.种类}）：{错误.消息}{日志文本}{沙箱文本}{升级}')
        成功={'logs':list(运行结局.输出)}
        if 运行结局.沙箱 is not None:
            成功['sandbox']=运行结局.沙箱.转字典()
        if 运行结局.值 is not None:
            成功['result']=运行结局.值
        return 成功

    @staticmethod
    def 创建工具(注册表:工具运行时,选项:dict)->工具定义:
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
        执行器=子派发执行器(注册表,已收)

        # 说明和参数模式在读取时才生成，好跟着运行时语言变
        def 渲染运行代码输出(_参数:object,值:object)->list:
            '渲染模型文本'
            return 程序输出渲染工具.渲染运行代码(值,已收.窥探运行时)

        def 跑传输(参数:dict,执行:工具执行)->dict:
            '跑程序'
            return 执行器.执行(参数,执行)

        def 呈现运行代码调用(参数:dict)->dict:
            '待处理呈现'
            return {
                'card':'generic',
                'title':参数['description'],
                'kind':'execute',
                'rawInput':参数['code'],
            }

        def 读描述()->str:
            '发出时读风味描述、执行说明与升级指引'
            运行时=已收.窥探运行时()
            说明=运行时.执行说明() if 运行时 is not None else ''
            文案=运行代码风味工具.解析风味(已收.窥探运行时).描述
            if 说明:
                文案=文案+' '+说明
            if 运行时 is not None:
                文案=文案+' 每个程序都从会话的当前目录启动。正在运行的程序保持各自的初始目录。'
            return 文案+运行代码风味工具.升级指引(运行时)

        def 读参数()->dict:
            '按当前风味重编译参数模式'
            规格={
                'description':{'type':'string','required':True,'description':运行代码描述参数文案},
                'code':{'type':'string','required':True,'description':运行代码风味工具.解析风味(已收.窥探运行时).代码描述},
            }
            规格.update(运行代码风味工具.控制参数(已收.窥探运行时()))
            return 工具定义工具.参数模式规格转json模式(规格)

        # 输出模式是固定的；说明、参数和执行体都晚绑定
        输出模式=工具定义工具.值模式规格转json模式({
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

代码sdk语言=('typescript','python')
