'本包异常类。只被一处抛出的语句留在业务文件'
from __future__ import annotations

__all__=[
    '表格预览错误','表格过大','表格超时','表格编码错误','表格打不开',
    'pdf工作线程失败','侧边栏文档预览错误',
]

class 侧边栏文档预览错误(Exception):
    '调用方没有传入页面时抛出'

class 表格预览错误(Exception):
    '表格打不开。调用方按子类选那一句说明，消息在子类里写全'

class 表格过大(表格预览错误,ValueError):
    '超过预览的字节或格子上限。缩小文件再试'
    def __init__(自身):
        '说明给预览页直接显示'
        super().__init__('此表格超过预览大小限制。')

class 表格超时(表格预览错误,TimeoutError):
    '解析没有在配置的时限内结束'
    def __init__(自身):
        '说明给预览页直接显示'
        super().__init__('打开表格超时。请缩小文件后重试。')

class 表格编码错误(表格预览错误,UnicodeError):
    '文本表格的字节解不开'
    def __init__(自身):
        '说明给预览页直接显示。UnicodeError 的五元构造不接受这一句，所以直接记到异常参数上'
        Exception.__init__(自身,'无法识别此文本文件的编码。请另存为 UTF-8 或带 BOM 的 UTF-16 后重试。')

class 表格打不开(表格预览错误,ValueError):
    '格式、内容或保护导致打不开。上面三种之外都是这一种'
    def __init__(自身):
        '说明给预览页直接显示'
        super().__init__('无法打开此表格。请检查文件格式、内容或密码保护。')

class pdf工作线程失败(Exception):
    '区分工作线程启动或传输失败与文档解析错误'
    种类='worker'
    def __init__(自身,原因:object=None):
        '记下原因供诊断。可见说明由 PDF 的失败说明负责'
        super().__init__()
        自身.name='PdfWorkerFailure'
        自身.kind='worker'
        if 原因 is not None:
            自身.__cause__=原因
