'sourceEventSeqs 的存储形态解码。编码侧只有旧格式迁移用，各迁移包自带，内核不需要'
from ....基础设施.通用工具 import 是否非负安全整数,最大安全整数

__all__=['解码序号范围']


def 解码序号范围(值,最大条目=最大安全整数):
    '展开 JSON 存储形态的 sourceEventSeqs'
    if not isinstance(值,list):
        raise TypeError('sourceEventSeqs 必须是数组')
    解码=[]
    有范围=False
    # 整数原样收下，二元组按闭区间展开
    for 条目 in 值:
        if isinstance(条目,int) and not isinstance(条目,bool):
            断言序号(条目)
            if len(解码)>=最大条目:
                raise TypeError('sourceEventSeqs 超出其事件序列')
            解码.append(条目)
            continue
        if not isinstance(条目,list) or len(条目)!=2:
            raise TypeError('sourceEventSeqs 范围条目必须是 [start, end] 对')
        起,止=条目
        断言序号(起)
        断言序号(止)
        if 止<起:
            raise TypeError('sourceEventSeqs 范围要求 start <= end')
        if 止-起+1>最大条目-len(解码):
            raise TypeError('sourceEventSeqs 范围超出其事件序列')
        解码.extend(range(起,止+1))
        有范围=True
    # 展开后的序号必须严格递增
    if 有范围 and any(前>=后 for 前,后 in zip(解码,解码[1:])):
        raise TypeError('sourceEventSeqs 范围必须严格递增')
    return 解码


def 断言序号(值):
    '校验 sourceEventSeqs 成员'
    if not 是否非负安全整数(值):
        raise TypeError('sourceEventSeqs 必须包含非负安全整数')
