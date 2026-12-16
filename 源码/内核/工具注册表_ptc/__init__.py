'''PTC 执行器：模型只直接看见 run_code，嵌套调用仍走工具运行时唯一的派发车道。

本包不再各自维护 SD 渲染表与运行时校验：那些与 tools 服务同源，重复一份就会分叉
'''
from dataclasses import dataclass as 数据类
from ...基础设施.通用工具 import 紧凑json编码
from ...工具.值 import 快照json值
from ..工具 import (
    仅代码指令,工具错误,sdk渲染器,解析并行上限,
    运行代码名,创建运行代码工具,
    json模式转ts,渲染工具sdk,json模式转py,渲染工具sdkpy,
)
from ..工具 import 工具未找到错误
from ..工具注册表_原生 import 执行工具批次
from . import 配置,异常
from .配置 import 配置
from .异常 import 代码运行失败错误

__all__=(
    '代码工具执行器','配置','代码运行失败错误',
    '运行代码名','创建运行代码工具',
    'json模式转ts','渲染工具sdk','json模式转py','渲染工具sdkpy',
    '工具注册表_ptc插件',
)#槽位名 name/apply/依赖/Config 不进此表

@数据类(frozen=True)
class 提示词段:
    '交给系统提示词的一段。键名是段落登记口的原字段'
    名称:object
    顺序:object
    文本:object
    插值:bool

    def 组字典(自身):
        '系统提示词按原键读取'
        return {
            'name':自身.名称,
            'order':自身.顺序,
            'text':自身.文本,
            'interpolate':自身.插值,
        }

@数据类(frozen=True)
class 执行器描述:
    '模型直接看见的模式与已知名。模式项仍是面向模型的字典'
    模式:tuple
    已知名:tuple

    def 组字典(自身):
        '工具运行时按 schemas、knownNames 读取'
        return {'schemas':list(自身.模式),'knownNames':list(自身.已知名)}

@数据类(frozen=True)
class 传输回调:
    '构建 run_code 时交给传输工具的能力回调。传输工具仍按原键收字典'
    要求运行时:object
    窥探运行时:object
    窥探审批:object
    解析沙箱政策:object
    解析工作目录:object
    并行上限:object
    整形派发日志:object

    def 组字典(自身):
        '创建传输工具前按原键组回'
        return {
            'requireRuntime':自身.要求运行时,
            'peekRuntime':自身.窥探运行时,
            'peekApprover':自身.窥探审批,
            'resolveSandboxPolicy':自身.解析沙箱政策,
            'resolveWorkingDirectory':自身.解析工作目录,
            'maxParallel':自身.并行上限,
            'shapeDispatchLog':自身.整形派发日志,
        }

@数据类(frozen=True)
class 沙箱会话参数:
    '有智能体时交给沙箱政策解析的会话'
    会话:object

    def 组字典(自身):
        '沙箱政策按 session 读取'
        return {'session':自身.会话}

class 代码工具执行器:
    '跑程序；嵌套工具调用走工具运行时已有的守卫与派发车道'
    def __init__(自身,上下文,配置值=None,最大并行=None):
        '校验子调用上限，并准备两段提示词'
        已校验=配置({} if 配置值 is None else 配置值)
        自身.上下文=上下文
        自身.最大并行=最大并行 if 最大并行 is not None else 解析并行上限(None)
        自身.最大并行子调用=已校验['maxParallelSubCalls']
        自身.传输=None#惰性 run_code
        提示=上下文.systemPrompt
        自身.段落表=(
            提示词段(
                'tools:ptc-only',提示.获取段落顺序('PTC_ONLY'),
                仅代码指令,False,
            ),
            提示词段(
                'tools:sdk',提示.获取段落顺序('TOOLS_SDK'),
                自身.渲染sdk,False,
            ),
        )

    def 要求运行时(自身):
        '读取已加载运行时；语言必须有 SDK 渲染器'
        运行时=自身.上下文.获取服务('ptcRuntime')
        if 运行时 is None:
            raise 工具错误('工具呈现 ptc 需要 PTC 运行时：请挂上 ptcRuntime 服务，或把 tools 的 mode 设为 native')
        语言=运行时.语言()
        if 语言 not in sdk渲染器:
            已知=', '.join(紧凑json编码(语言名) for 语言名 in sdk渲染器)
            raise 工具错误('PTC 运行时报告的语言 '+紧凑json编码(语言)+' 没有 SDK 渲染器；已登记的有 '+已知)
        return 运行时

    def 渲染sdk(自身,工具列表):
        '按运行时语言渲染 SDK；渲染器来自工具包'
        运行时=自身.要求运行时()
        渲染=sdk渲染器[运行时.语言()]
        模式列表=[]
        for 定义 in 工具列表:
            项=自身.上下文.tools.投影模式(定义,False)
            try:
                输出=快照json值(定义.输出模式)
            except ValueError:
                raise 工具错误('工具 "'+定义.名称+'" 的输出模式在 SDK 投影前必须是无损 JSON') from None
            项['output']=输出
            模式列表.append(项)
        return 渲染(模式列表)

    def 描述(自身,_工具列表):
        '模型只能直接看见 run_code'
        return 执行器描述(
            (自身.上下文.tools.投影模式(自身.要求传输(),False),),
            (运行代码名,),#顺序校验只认传输
        ).组字典()

    def 拒绝直接调用(自身,名):
        '非传输的模型直呼在策略之前拒绝'
        if 名==运行代码名:
            return None
        return 工具未找到错误(名,'只能直接调用 `'+运行代码名+'`；请在 `'+运行代码名+'` 程序内部调用 `'+名+'`')

    def 要求传输(自身):
        '惰性构建 run_code；子调用上限用本执行器的配置'
        if 自身.传输 is not None:
            return 自身.传输
        工具=自身.上下文.tools
        def 窥探运行时():
            '组装描述时可以没有运行时'
            return 自身.上下文.获取服务('ptcRuntime')

        def 窥探审批():
            '升级审批可以没有'
            return 自身.上下文.获取服务('approval')

        def 解析沙箱政策(执行):
            '有围栏的运行时必须能解析站立政策'
            政策=自身.上下文.获取服务('sandboxPolicy')
            if 政策 is None:
                raise 工具错误('受围栏约束的 PTC 运行时必须配有 sandboxPolicy 服务')
            if 执行.智能体 is None:
                return 政策.解析({})
            return 政策.解析(沙箱会话参数(执行.智能体.session).组字典())

        def 解析工作目录(执行):
            '有智能体时必须有工作目录服务'
            if 执行.智能体 is None:
                return None
            目录=自身.上下文.获取服务('workingDirectory')
            if 目录 is None:
                raise 工具错误('带智能体的 run_code 必须配有 workingDirectory 服务')
            return 目录.ensure(执行.智能体,None)

        def 整形日志(派发):
            '走注册表上已有的瀑布'
            return 工具.整形派发日志(派发)
        自身.传输=创建运行代码工具(工具,传输回调(
            自身.要求运行时,窥探运行时,窥探审批,
            解析沙箱政策,解析工作目录,
            自身.最大并行子调用,整形日志,
        ).组字典())
        return 自身.传输

    def 执行(自身,输入):
        '外层批次走工具运行时唯一的派发车道'
        return 执行工具批次(输入,自身.上下文.tools,自身.最大并行)

class 工具注册表_ptc插件:
    '在挂载作用域选择 PTC 执行'
    依赖=['tools','systemPrompt','ptcRuntime']
    Config=配置

    def __init__(自身,上下文,配置值=None):
        '记下上下文与原始配置'
        自身.上下文=上下文
        自身.配置值=配置值

    def 初始化(自身):
        '把代码执行器交给 tools'
        自身.上下文.tools.设置执行器(代码工具执行器(自身.上下文,自身.配置值))

default=工具注册表_ptc插件
