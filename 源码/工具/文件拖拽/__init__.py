'导出文件命名、浏览器传输令牌类型，以及原生的字节或资源请求。句柄与请求身份是字符串，铸造时走标识构造，本包不另定义品牌'
from __future__ import annotations
lazy import mimetypes
lazy import re#模块层编译一次
lazy from typing import Literal,NotRequired,Protocol,TypedDict

__all__=[
    '文件拖拽令牌类型','拖拽文件名','桌面字节来源','桌面资源来源','桌面文件拖拽','拖拽文件名工具',
]

#原始字节留在所属应用，不放进这个传输令牌
文件拖拽令牌类型='application/x-dsh-file'

#文件名按 Windows 规则去掉分隔符、控制字符、首尾点和设备名；MIME 参数不进入后缀
非法名字符=re.compile(r'[<>:"/\\|?*\x00-\x1f]',re.ASCII)
首尾点空白=re.compile(r'^[. ]+|[. ]+\Z',re.ASCII)
参数尾=re.compile(r';.*\Z',re.ASCII|re.DOTALL)
前导点=re.compile(r'^\.',re.ASCII)
非法后缀字符=re.compile(r'[^a-z\d_-]',re.ASCII|re.IGNORECASE)
设备名=re.compile(r'^(con|prn|aux|nul|com[1-9¹²³]|lpt[1-9¹²³])(?:\.|\Z)',re.ASCII|re.IGNORECASE)

class 拖拽文件名(TypedDict):
    '调用方提供的导出命名，Web 与 Desktop 共用'
    mediaType:str
    name:NotRequired[str]#调用方名称；缺席当 file
    outputExtension:NotRequired[str]#显式后缀，可带点

class 桌面字节来源(拖拽文件名):
    '拷贝完整字节'
    kind:Literal['bytes']
    bytes:bytes

class 桌面资源来源(拖拽文件名):
    '请宿主授权借用资源'
    kind:Literal['resource']
    address:str#会话资源地址
    sha256:NotRequired[str]#可选内容校验
    size:NotRequired[int]#可选字节大小

class 桌面文件拖拽(Protocol):
    '原生文件操作；任何请求都不接受渲染进程的原始文件系统路径。句柄与请求身份交给标识构造'

    #这些操作只是宿主要实现的声明，本包没有文件句柄可以执行
    def 准备(自身,来源:桌面字节来源|桌面资源来源,请求身份:str)->str|None:
        '准备字节或可核验资源。返回标识构造标记过的句柄；资源需要字节拷贝时没有返回'
        raise NotImplementedError('桌面文件拖拽由宿主实现')

    def 取消(自身,请求身份:str):
        '取消未完成的准备并释放尚未使用的资源'
        raise NotImplementedError('桌面文件拖拽由宿主实现')

    def 开始(自身,句柄:str)->bool:
        '已准备的文件开始拖放。操作系统接受则为真'
        raise NotImplementedError('桌面文件拖拽由宿主实现')

    def 释放(自身,句柄:str):
        '释放未使用的准备；操作系统已交付的临时文件有一段有界的读取宽限'
        raise NotImplementedError('桌面文件拖拽由宿主实现')

class 拖拽文件名工具:
    '按 UTF-8 字节截断文本，并解析平台安全的导出文件名'

    @staticmethod
    def 按字节截断(文本:str,字节数:int)->str:
        '按 UTF-8 字节留下前缀，切点落在字符边界'
        结果=[]
        剩余=字节数
        for 字符 in 文本:
            长度=len(字符.encode('utf-8'))
            if 长度>剩余:
                break
            结果.append(字符)
            剩余-=长度
        return ''.join(结果)

    @staticmethod
    def 解析拖拽文件名(请求:拖拽文件名)->str:
        """解析一个平台安全的导出文件名。显式后缀优先；兼容的已有后缀保留。
        已知冲突按声明的 MIME 替换；未知 MIME 不拒绝调用方给出的名称。
        只在需要时补 MIME 后缀"""
        名称=请求['name'] if 'name' in 请求 and 请求['name'] is not None else 'file'
        干净=首尾点空白.sub('',非法名字符.sub('_',名称)) or 'file'
        点位置=干净.rfind('.')
        现有='' if 点位置<0 else 干净[点位置+1:]
        声明=参数尾.sub('',请求['mediaType']).strip().lower()
        if 声明=='':
            首选=None
        else:
            扩展=mimetypes.guess_extension(声明,strict=False)
            if not 扩展:
                首选=None
            elif 扩展.startswith('.'):
                首选=扩展[1:]
            else:
                首选=扩展
        if 声明=='' or 现有=='':
            兼容=False
        else:
            全部=mimetypes.guess_all_extensions(声明,strict=False) or []
            小写=现有.lower()
            兼容=False
            for 扩展 in 全部:
                去点后缀=扩展[1:] if 扩展.startswith('.') else 扩展
                if 去点后缀==小写:
                    兼容=True
                    break
        输出后缀=请求['outputExtension'] if 'outputExtension' in 请求 else None
        if 输出后缀 is None:
            显式=''
        else:
            显式=非法后缀字符.sub('',前导点.sub('',输出后缀,count=1))
        if 显式:
            选定=显式
        elif 现有=='' or (首选 is not None and not 兼容):
            选定=首选
        else:
            选定=现有
        if 选定:
            词干=干净 if 点位置<0 else 干净[:点位置]
            干净=词干+'.'+选定
        #Windows 设备名加前缀躲开；整名按 UTF-8 截到 255 字节，后缀单独最多 32 字节
        if 设备名.search(干净):
            干净='_'+干净
        末点=干净.rfind('.')
        尾巴='' if 末点<0 else 干净[末点:]
        词干=干净 if 末点<0 else 干净[:末点]
        后缀尾巴=拖拽文件名工具.按字节截断(尾巴,32)
        词干预算=255-len(后缀尾巴.encode('utf-8'))
        return 拖拽文件名工具.按字节截断(词干,词干预算)+后缀尾巴
