'确定性工具结果修剪的配置解析'
from __future__ import annotations
from ...工具.值 import 解析数据类,字段
from .异常 import 工具结果裁剪错误

修剪标记='\n\n[... tool result middle pruned ...]\n\n'

@解析数据类(错误=工具结果裁剪错误)
class 修剪预算:
    '一次修剪的码点预算。配置键 thresholdChars、headChars、tailChars 在解析时读入'
    阈值:int=字段(键名='thresholdChars',最小值=1,默认值=8192)
    开头:int=字段(键名='headChars',最小值=0,默认值=4096)
    结尾:int=字段(键名='tailChars',最小值=0,默认值=1024)

    def __post_init__(自身):
        '头部、修剪标记与尾部保留的码点之和不能超过阈值'
        发出码点=自身.开头+len(修剪标记)+自身.结尾
        if 发出码点>自身.阈值:
            raise 工具结果裁剪错误(
                f'headChars + marker + tailChars ({发出码点}) 不能超过 thresholdChars ({自身.阈值})')

    @classmethod
    def 从配置(类,配置:dict|None=None)->修剪预算:
        '解析并校验修剪预算。thresholdChars、headChars、tailChars 是配置字段，只在这里读'
        if 配置 is None:
            配置={}
        return 类.解析(配置)

默认预算=修剪预算()

