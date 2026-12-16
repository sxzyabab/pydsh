'GitHub 签名校验用的有界 HTTP 正文读取'
from .异常 import 网络钩子http错误#不含请求数据的 HTTP 拒绝

__all__=['网络钩子http错误','读取内容长度','读取有界utf8正文']

def 读取内容长度(请求):
    """解析十进制 Content-Length；歧义头或越界值直接拒绝。
    请求为 webServer 对象
    """
    头表=请求.headers
    if 'content-length' not in 头表:
        return None
    长度头=头表['content-length']
    if isinstance(长度头,list):
        if len(长度头)==0:
            return None
        长度头=长度头[0]
    文本=str(长度头)
    if 文本=='' or not 文本.isdigit() or (文本!='0' and 文本.startswith('0')):#禁止前导零
        raise 网络钩子http错误(400,'invalid Content-Length')
    长度=int(文本)
    if 长度<0 or 长度>9007199254740991:#外来 JSON 安全整数上限
        raise 网络钩子http错误(413,'请求体过大')
    return 长度

def 读取有界utf8正文(请求,最大字节):
    '读取一次请求正文为精确、有界的 UTF-8 文本'
    声明长度=读取内容长度(请求)
    if 声明长度 is not None and 声明长度>最大字节:
        raise 网络钩子http错误(413,'请求体过大')
    块列表=[]
    大小=0
    while True:
        片段=请求.read(65536)
        if len(片段)==0:
            break
        if isinstance(片段,str):
            片段=片段.encode('utf-8')
        大小+=len(片段)
        if 大小>最大字节:
            raise 网络钩子http错误(413,'请求体过大')
        块列表.append(片段)
    try:
        return b''.join(块列表).decode('utf-8')#严格 UTF-8
    except UnicodeDecodeError:
        raise 网络钩子http错误(400,'请求体不是合法的 UTF-8')
