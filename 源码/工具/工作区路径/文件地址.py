'文件地址使用 dsh-resource://file/。session 段带会话标识，absolute 段带绝对路径。通用命名路径指以双斜杠开头的 UNC'
from __future__ import annotations
lazy from urllib.parse import quote,unquote

__all__=['文件地址工具']

文件地址前缀='dsh-resource://file/'

class 文件地址工具:
    'dsh-resource://file/ 地址的分段编码、盘符判定与解析'

    @staticmethod
    def 编码段(路径段:str)->str:
        '组件编码一个 id 或路径段，保留 `:` 字面以便盘符'
        return quote(路径段,safe=':')

    @staticmethod
    def 编码路径(路径:str)->str:
        '按段编码 `/` 分隔路径'
        return '/'.join(文件地址工具.编码段(路径段) for 路径段 in 路径.split('/'))

    @staticmethod
    def 是否盘符段(路径段:str|None)->bool:
        '解码后的首路径段是否为视窗盘符（`C:`）'
        return 路径段 is not None and len(路径段)==2 and 路径段[0].isalpha() and 路径段[1]==':'

    @staticmethod
    def 会话文件地址(会话标识:str,路径:str)->str:
        '构建经一个会话读取的文件地址'
        规范=路径.replace('\\','/')
        while 规范.startswith('./'):
            规范=规范[2:]
        return 文件地址前缀+'session/'+文件地址工具.编码段(会话标识)+'/'+文件地址工具.编码路径(规范)

    @staticmethod
    def 绝对文件地址(路径:str)->str:
        '按绝对路径构建文件地址'
        规范=路径.replace('\\','/')
        是通用命名路径=规范.startswith('//')
        绝对=规范.lstrip('/')
        return 文件地址前缀+'absolute/'+('/' if 是通用命名路径 else '')+文件地址工具.编码路径(绝对)

    @staticmethod
    def 解析文件地址(地址:str)->dict|None:
        '把文件地址读回各部分，不解析 `.` 或 `..`'
        try:
            if not 地址.startswith(文件地址前缀):
                return None
            去前缀地址=地址[len(文件地址前缀):]
            #问号和井号后面不是路径
            for 截断符 in ('?','#'):
                截断位置=去前缀地址.find(截断符)
                if 截断位置!=-1:
                    去前缀地址=去前缀地址[:截断位置]
            地址段列表=去前缀地址.split('/')
            if len(地址段列表)==0:
                return None
            作用域=地址段列表[0]
            其余=地址段列表[1:]
            if 作用域=='session':
                if len(其余)==0:
                    return None
                标识=其余[0]
                路径段=其余[1:]
                if 标识=='' or len(路径段)==0:
                    return None
                return {'scope':'session','sessionId':unquote(标识),'path':'/'.join(unquote(路径段文本) for 路径段文本 in 路径段)}
            if 作用域=='absolute':
                是通用命名路径=len(其余)>0 and 其余[0]=='' and len(其余)>1
                路径段=[unquote(编码后段) for 编码后段 in (其余[1:] if 是通用命名路径 else 其余)]
                if len(路径段)==0 or 路径段[0]=='':
                    return None
                #UNC 用空的第一段表示；盘符不再加根斜杠，其余绝对路径补上 /
                if 是通用命名路径:
                    return {'scope':'absolute','path':'//'+'/'.join(路径段)}
                if 文件地址工具.是否盘符段(路径段[0]):
                    return {'scope':'absolute','path':'/'.join(路径段)}
                return {'scope':'absolute','path':'/'+'/'.join(路径段)}
            return None
        #类型不对或解码失败时没有地址，不把异常抛给调用方
        except (TypeError,ValueError,AttributeError):
            return None
