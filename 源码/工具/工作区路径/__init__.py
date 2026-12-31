'视窗风格路径指 Windows 盘符或 UNC 双斜杠前缀。文件地址方案是 dsh-resource://file/，句柄字符串由标识构造铸造，本包不另定义品牌'
from __future__ import annotations
lazy import re
lazy from urllib.parse import quote as 编码组件,urljoin as 拼接网址
lazy from .文件地址 import 文件地址工具

__all__=[
    '工作区路径工具','文件地址工具',
]

class 工作区路径工具:
    '工作区路径的绝对判定、解析、展示拆分与文件地址铸造'

    @staticmethod
    def 是否视窗风格路径(路径文本:str)->bool:
        '路径是否使用视窗盘符或双斜杠网络前缀'
        return bool(re.match(r'^[A-Za-z]:[/\\]',路径文本)) or 路径文本.startswith('\\\\')

    @staticmethod
    def 是否绝对工作区路径(路径:str)->bool:
        '路径是否为宿主接受的任一种绝对拼写'
        return 路径.startswith('/') or 工作区路径工具.是否视窗风格路径(路径)

    @staticmethod
    def 解析工作区路径(工作目录:str|None,路径:str)->str:
        '把工作区相对路径解析成路径操作用的宿主拼写'
        if 工作区路径工具.是否绝对工作区路径(路径):
            return 路径
        if 工作目录 is None or 工作目录=='':
            return 路径
        分隔符='\\' if 工作区路径工具.是否视窗风格路径(工作目录) and '\\' in 工作目录 else '/'
        目录基=re.sub(r'[/\\]+$','',工作目录)
        相对=re.sub(r'^[/\\]+','',路径)
        return 目录基+分隔符+相对

    @staticmethod
    def 缩写家目录路径(路径:str,家目录:str|None=None)->str:
        '为展示缩写 POSIX 家目录'
        if 家目录 is None or 家目录=='':
            return 路径
        if 工作区路径工具.是否视窗风格路径(路径) or 工作区路径工具.是否视窗风格路径(家目录):
            return 路径
        家目录根=re.sub(r'/+$','',家目录)
        if 家目录根=='' or 家目录根=='/':
            return 路径
        if re.sub(r'/+$','',路径)==家目录根:
            return '~'
        if 路径.startswith(家目录根+'/'):
            return '~'+路径[len(家目录根):]
        return 路径

    @staticmethod
    def 工作区标题自(路径:str)->str:
        '读出工作区路径的最后非空段供展示'
        修剪=re.sub(r'[/\\]+$','',路径)
        正斜杠位置=修剪.rfind('/')
        反斜杠位置=修剪.rfind('\\')
        分隔符=正斜杠位置 if 正斜杠位置>反斜杠位置 else 反斜杠位置
        return 修剪[分隔符+1:]

    @staticmethod
    def 路径展示拆分(路径:str)->dict:
        '为展示拆分路径：目录前缀与末段'
        修剪=re.sub(r'[/\\]+$','',路径)
        if 修剪=='':
            return {'directory':'','name':路径}
        正斜杠位置=修剪.rfind('/')
        反斜杠位置=修剪.rfind('\\')
        切开=(正斜杠位置 if 正斜杠位置>反斜杠位置 else 反斜杠位置)+1
        return {'directory':修剪[:切开],'name':修剪[切开:]}

    @staticmethod
    def 文件地址为(会话标识:str,工作目录:str|None,路径:str)->str:
        '调用方持有路径时的地址：相对或会话工作区内绝对→session；根外绝对仍会话作用域保留绝对路径'
        规范=路径.replace('\\','/')
        if not 工作区路径工具.是否绝对工作区路径(规范):
            return 文件地址工具.会话文件地址(会话标识,规范)
        工作目录根='' if 工作目录 is None else re.sub(r'/+$','',工作目录.replace('\\','/'))
        if 工作目录根!='' and 规范==工作目录根:
            return 文件地址工具.会话文件地址(会话标识,'')
        if 工作目录根!='' and 规范.startswith(工作目录根+'/'):
            return 文件地址工具.会话文件地址(会话标识,规范[len(工作目录根)+1:])
        return 文件地址工具.会话文件地址(会话标识,规范)

    @staticmethod
    def 文件媒体网址(基址:str,路径:str)->str|None:
        '经已认证文件路由寻址已解码的绝对路径。不支持的传输或非绝对路径返回 None'
        if (not re.match(r'^https?:',基址) and not 基址.startswith('dsh-app://app/')) or not 工作区路径工具.是否绝对工作区路径(路径):
            return None
        #UNC 和控制字符不进文件路由；编码字符集与 encodeURIComponent 相同
        if re.match(r'^[/\\]{2}',路径) or re.search(r'[\u0000-\u001f\u007f]',路径):
            return None
        return 拼接网址(基址,'api/file?path='+编码组件(路径,safe="-_.!~*'()"))

    @staticmethod
    def 相对化到工作目录(文本:str,工作目录:str|None)->str:
        '从工作区根起的绝对路径去掉工作区根（仅展示）'
        if 工作目录 is None or 工作目录=='':
            return 文本
        工作目录根=re.sub(r'[/\\]+$','',工作目录)
        if 文本.startswith(工作目录根+'/') or 文本.startswith(工作目录根+'\\'):
            return 文本[len(工作目录根)+1:]
        return 文本
