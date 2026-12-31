from __future__ import annotations
lazy from collections.abc import Callable as 可调用
lazy from ..异常 import pdf工作线程失败
__all__=['打开pdf']

def 打开pdf(数据:object,报告失败:可调用)->dict:
    '用本进程工作线程打开整份 PDF。无 PDF.js 时报告失败并拆除'
    已关=[False]

    def 拆除():
        '幂等清理'
        已关[0]=True
        return None

    def 取文档():
        '加载文档；无后端则失败'
        if 已关[0]:
            raise RuntimeError('已关闭')
        错误体=pdf工作线程失败(None)
        报告错=None
        try:
            报告失败(错误体)
        except Exception as 回调错:
            报告错=回调错
        拆除()
        if 报告错 is not None:
            raise 错误体 from 报告错
        raise 错误体

    return {'document':取文档,'dispose':拆除}
