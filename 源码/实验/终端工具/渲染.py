'持久终端工具结果的模型与 UI 渲染'
from __future__ import annotations
lazy from ...工具.输出保留 import 文本保留器
lazy from ...基础设施.通用工具 import utf8字节数

截断标记='\n[output truncated]'

class 终端渲染工具:
    '终端文本按字节上限保留、封顶与拼装'
    @staticmethod
    def 保留文本(文本:str,最大字节:int,种类:str)->str:
        '按 head 或 tail 策略压进字节上限'
        if 种类=='head':
            保留器=文本保留器(前缀字节=最大字节)
        elif 种类=='tail':
            保留器=文本保留器(后缀字节=最大字节)
        else:
            raise ValueError('未知的保留种类：'+repr(种类))
        保留器 << 文本
        return 保留器.收尾().文本

    @staticmethod
    def 正文加后缀封顶(正文:str,元数据:str,上游截断:bool,最大字节:int)->str:
        '正文加元数据并封顶'
        后缀=元数据+(截断标记 if 上游截断 else '')
        完整=正文+后缀
        if utf8字节数(完整)<=最大字节:
            return 完整
        后缀=元数据+截断标记
        固定字节=utf8字节数(后缀)
        if 固定字节>=最大字节:
            return 终端渲染工具.保留文本(后缀,最大字节,'tail')
        return 终端渲染工具.保留文本(正文,最大字节-固定字节,'tail')+后缀
