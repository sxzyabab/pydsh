'sourceEventSeqs 的存储形态解码。编码侧只有旧格式迁移用，各迁移包自带，内核不需要'
from __future__ import annotations
lazy from ....基础设施.通用工具 import 是否整值数

__all__=['序号范围工具']

class 序号范围工具:
    'sourceEventSeqs 存储形态与序号列表之间的转换'

    @staticmethod
    def 解码序号范围(值:list,最大条目:int|None=None)->list:
        '展开 JSON 存储形态的 sourceEventSeqs；最大条目为 None 时不限条数'
        if not isinstance(值,list):
            raise TypeError('sourceEventSeqs 必须是数组')
        解码=[]
        有范围=False
        # 整数原样收下，二元组按闭区间展开
        for 条目 in 值:
            if isinstance(条目,int) and not isinstance(条目,bool):
                if not (是否整值数(条目) and 条目>=0):
                    raise TypeError('sourceEventSeqs 必须包含非负整数')
                if 最大条目 is not None and len(解码)>=最大条目:
                    raise TypeError('sourceEventSeqs 超出其事件序列')
                解码.append(条目)
                continue
            if not isinstance(条目,list) or len(条目)!=2:
                raise TypeError('sourceEventSeqs 范围条目必须是 [start, end] 对')
            起,止=条目
            for 序号 in (起,止):
                if not (是否整值数(序号) and 序号>=0):
                    raise TypeError('sourceEventSeqs 必须包含非负整数')
            if 止<起:
                raise TypeError('sourceEventSeqs 范围要求 start <= end')
            if 最大条目 is not None and 止-起+1>最大条目-len(解码):
                raise TypeError('sourceEventSeqs 范围超出其事件序列')
            解码.extend(range(起,止+1))
            有范围=True
        # 展开后的序号必须严格递增
        if 有范围 and any(前>=后 for 前,后 in zip(解码,解码[1:])):
            raise TypeError('sourceEventSeqs 范围必须严格递增')
        return 解码
