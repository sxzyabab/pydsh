'页面里选中的导出文件直接交给宿主服务。不再经浏览器请求 connection'
from .异常 import 导出来源错误
__all__=['读出字节','文件字节数','文件大小文本']

def 读出字节(文件):
    'File、Blob 或已经在手里的字节都收成 bytes'
    if isinstance(文件,(bytes,bytearray)):
        return bytes(文件)
    if hasattr(文件,'arrayBuffer') and callable(文件.arrayBuffer):
        缓冲=文件.arrayBuffer()
        if isinstance(缓冲,(bytes,bytearray)):
            return bytes(缓冲)
        if hasattr(缓冲,'tobytes') and callable(缓冲.tobytes):
            return 缓冲.tobytes()
        return bytes(缓冲)
    raise 导出来源错误('unreadable-archive','读不出所选导出文件的字节')

def 文件字节数(文件):
    '页面 File 上的 size。没有就没有结果'
    大小=getattr(文件,'size',None)
    if isinstance(大小,bool) or not isinstance(大小,int) or 大小<0:
        return None
    return 大小

def 文件大小文本(字节数):
    '对话框里显示的短尺寸'
    if 字节数<1024:
        return str(字节数)+' B'
    if 字节数<1024*1024:
        return str(round(字节数/1024))+' KB'
    if 字节数<1024*1024*1024:
        return str(round(字节数/(1024*1024)))+' MB'
    return str(round(字节数/(1024*1024*1024)))+' GB'
