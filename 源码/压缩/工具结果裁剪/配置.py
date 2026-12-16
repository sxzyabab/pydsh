'确定性工具结果修剪的配置解析'
from dataclasses import dataclass
from ...基础设施.通用工具 import 是否整值数
from .异常 import 工具结果裁剪错误

修剪标记='\n\n[... tool result middle pruned ...]\n\n'

@dataclass(frozen=True)
class 修剪预算:
    '一次修剪的码点预算。配置键 thresholdChars、headChars、tailChars 在解析时读入'
    阈值:int
    开头:int
    结尾:int

默认预算=修剪预算(8192,4096,1024)
配置键集合=frozenset(('thresholdChars','headChars','tailChars'))

def 校验正整数(名称,值):
    '字段必须是正整数。收成 int 返回'
    if not 是否整值数(值) or 值<=0:
        raise 工具结果裁剪错误(f'ToolResultPruneConfig: {名称} ({值}) 必须是正整数')
    return int(值)

def 校验非负整数(名称,值):
    '字段必须是非负整数。收成 int 返回'
    if not 是否整值数(值) or 值<0:
        raise 工具结果裁剪错误(f'ToolResultPruneConfig: {名称} ({值}) 必须是非负整数')
    return int(值)

def 解析配置(配置=None):
    '解析并校验修剪预算。thresholdChars、headChars、tailChars 是配置字段，只在这里读'
    if 配置 is None:
        配置={}
    for 键 in 配置:
        if 键 not in 配置键集合:
            raise 工具结果裁剪错误(f'ToolResultPruneConfig: 未知键 {键!r}（允许: thresholdChars, headChars, tailChars）')
    阈值=校验正整数('thresholdChars',配置['thresholdChars'] if 'thresholdChars' in 配置 else 默认预算.阈值)
    开头=校验非负整数('headChars',配置['headChars'] if 'headChars' in 配置 else 默认预算.开头)
    结尾=校验非负整数('tailChars',配置['tailChars'] if 'tailChars' in 配置 else 默认预算.结尾)
    发出码点=开头+len(修剪标记)+结尾
    if 发出码点>阈值:
        raise 工具结果裁剪错误(
            f'ToolResultPruneConfig: headChars + marker + tailChars ({发出码点}) 不能超过 thresholdChars ({阈值})')
    return 修剪预算(阈值,开头,结尾)
