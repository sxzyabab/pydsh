'运行选项是一次钩子执行的配置。运行结果带解码后的钩子输出和墙钟毫秒'
import json
from ...基础设施.通用工具 import 紧凑json编码
from .编解码 import 解析钩子输出

默认钩子超时毫秒=600000#单条钩子的参考默认超时，10 分钟
运行选项=dict
运行结果=dict

def 读取文本(捕获):
    '从已收集输出映射取出 text。捕获是命令包返回的 dict'
    if 捕获 is None:
        return ''
    if 'text' not in 捕获:
        return ''
    文本=捕获['text']
    return 文本 if isinstance(文本,str) else ''

def 执行钩子(外壳,钩子,选项,现在):
    '用序列化 stdin 执行钩子并解码其结果。钩子自己的秒级超时覆盖默认值；基础设施拒绝变成没有退出码的结果。现在() 返回单调纳秒'
    #超时：钩子给了秒就换算，否则用默认毫秒
    开始=现在()
    if 'timeoutSec' in 钩子:
        超时毫秒=int(钩子['timeoutSec']*1000)
    else:
        超时毫秒=选项['defaultTimeoutMs']
    换行=选项['trailingNewline'] if 'trailingNewline' in 选项 else False
    载荷文本=紧凑json编码(选项['payload'])
    if 换行 is True:
        载荷文本=载荷文本+'\n'
    请求={'command':钩子['command'],'timeoutMs':超时毫秒,'stdin':载荷文本}
    if 'cwd' in 选项 and 选项['cwd'] is not None:
        请求['workdir']=选项['cwd']
    if 'env' in 选项 and 选项['env'] is not None:
        请求['env']=选项['env']
    期望事件名=选项['expectedEventName'] if 'expectedEventName' in 选项 else None
    #跑命令；基础设施拒绝变成没有退出码的结果
    try:
        结果=外壳.运行(外壳.解析(请求))
        退出码=结果['exitCode'] if 'exitCode' in 结果 else None
        return {
            'output':解析钩子输出(退出码,读取文本(结果['stdout'] if 'stdout' in 结果 else None),读取文本(结果['stderr'] if 'stderr' in 结果 else None),期望事件名),
            'durationMs':(现在()-开始)//1000000,
        }
    except Exception as 错误:
        #命令包异常基类随 bash/powershell 实现变化，契约未钉死到单一类型；基础设施拒绝必须变成非阻断结果
        消息=str(错误)
        return {
            'output':解析钩子输出(None,'',消息),
            'durationMs':(现在()-开始)//1000000,
        }
