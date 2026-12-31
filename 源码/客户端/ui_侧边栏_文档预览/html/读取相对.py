from __future__ import annotations
lazy from collections.abc import Callable as 可调用
lazy import re
lazy from urllib.parse import unquote as 百分号解码
lazy from ..服务.远程过程调用 import 文档文件字节
__all__=['创建读取超文本相对']
_绝对路径=re.compile(r'^(?:[a-z][a-z\d+.-]*:|[/\\])',re.IGNORECASE|re.ASCII)


def 创建读取超文本相对(关联读取:可调用,地址:str)->可调用:
    '把包读取器绑到原 HTML 文件地址'

    def 读取(引用:str)->dict:
        '剥离查询/片段、解码路径并保留 Host 失败'
        问=引用.find('?')
        井=引用.find('#')
        切=-1
        if 问>=0:
            切=问
        if 井>=0 and (切<0 or 井<切):#更靠前的片段
            切=井
        路径=百分号解码(引用 if 切<0 else 引用[:切])
        if 路径=='' or _绝对路径.search(路径) is not None or '\0' in 路径 or '\\' in 路径:
            raise ValueError('HTML 依赖必须使用相对文件路径')
        结果=关联读取(地址,路径)#RemoteResult
        if not 结果['ok']:
            raise RuntimeError(结果['error']['message'] if 'message' in 结果['error'] else '读取失败')
        return 文档文件字节(结果['value'])

    return 读取
