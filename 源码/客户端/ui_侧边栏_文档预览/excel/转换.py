from __future__ import annotations
lazy from ..配置 import 表格上限
lazy from ..异常 import 表格过大
lazy from .xlsx import 转换xlsx
lazy from .xls import 转换xls
lazy from .分隔文本 import 转换分隔文本

__all__=['转换excel']

def 转换excel(字节:bytes,格式:str,上限:表格上限)->dict:
    '按后缀解码工作簿，不重算已存公式'
    if len(字节)>上限.最大字节:
        raise 表格过大()
    if 格式=='xlsx':
        return 转换xlsx(字节,上限)
    if 格式=='xls':
        return 转换xls(字节,上限)
    return 转换分隔文本(字节,格式,上限)
