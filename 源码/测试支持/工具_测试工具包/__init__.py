'测试用的内容工具夹具，以及单次工具执行'
from __future__ import annotations
from typing import TYPE_CHECKING as 仅类型检查
from ...基础设施.通用工具 import 紧凑json编码
from ...内核.工具 import 工具定义工具
if 仅类型检查:
    from ...依赖.cordis import 上下文
    from ...内核.工具 import 工具定义

__all__=['定义内容工具夹具','执行工具夹具','执行模型工具夹具']

内容值模式={'type':'array','items':{'type':'json'}}#内容数组就是规范值


def 定义内容工具夹具(选项:dict)->工具定义:
    '把内容块当成规范 JSON 值。产品工具要声明自己的输出'
    def 渲染(_参数:object,值:object)->object:
        '规范值就是内容块'
        return 值
    定义选项=dict(选项)#执行体原样留下，类型包装在 Python 里没有对应物
    定义选项['output']={'schema':内容值模式,'render':渲染}
    return 工具定义工具.定义工具(定义选项)


def 执行工具夹具(上下文:上下文,输入:dict)->dict:
    '直接跑一次完整管线：准备、派发、最终化、收尾'
    return 上下文.tools.执行(输入)


def 执行模型工具夹具(上下文:上下文,输入:dict)->object:
    '把一次原始调用交给已选执行器，不写根会话日志'
    try:
        参数文本=紧凑json编码(输入['arguments'])#紧凑文本，对齐 JSON.stringify
    except (TypeError,ValueError) as 编码错误:
        raise TypeError('模型工具夹具的参数必须能编成 JSON') from 编码错误
    批次={
        'calls':[{'type':'tool-call','id':输入['callId'],'name':输入['name'],'arguments':参数文本}],
        'signal':输入['signal'],
    }#执行器看见的是文本参数，不是解析后的对象
    if 'agent' in 输入 and 输入['agent'] is not None:
        批次['agent']=输入['agent']#缺省不带，执行器就没有智能体
    if 'toolSet' in 输入 and 输入['toolSet'] is not None:
        批次['toolSet']=输入['toolSet']
    批结果=上下文.tools.选择执行器(批次.get('agent')).执行(批次)#选定后当前线程拿到批次字典
    if len(批结果['results'])==0:
        raise RuntimeError('执行器没有返回模型工具夹具的结果')
    return 批结果['results'][0]['result']
