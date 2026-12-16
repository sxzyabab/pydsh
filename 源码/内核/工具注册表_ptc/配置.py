'程序子调用并发上限。挂载与直接构造共用这一份校验，缺省沿用工具服务的默认值'
from ..工具 import 解析并行上限

__all__=('配置',)#英文槽 Config 不进此表

def 配置(数据=None):
    '校验程序子调用并发：缺省十个，必须是正整数；1 表示串行'
    if 数据 is None:
        数据={}
    if not isinstance(数据,dict):
        raise TypeError('ptc 工具执行器的配置必须是对象')
    return {'maxParallelSubCalls':解析并行上限(数据.get('maxParallelSubCalls'))}
