'经发行版元数据读取插件展示信息：名称、摘要与长描述，不求值插件代码'
from __future__ import annotations
lazy import os
lazy from ....基础设施.通用工具 import 构造dataurl
lazy from .包路由 import 裸包名
lazy from ..配置档.模块回退 import 原生包目录,venv模块目录,配置档venv,模块所属发行版,发行版目录
lazy from ..异常 import 启动错误
lazy import importlib.metadata as 元数据

__all__=['解析插件资源','读取插件展示信息']

最大图标字节=256*1024
图标媒体类型=frozendict({
    '.svg':'image/svg+xml','.png':'image/png','.jpg':'image/jpeg',
    '.jpeg':'image/jpeg','.webp':'image/webp',
})
描述字节上限=4096

################################ 发行版定位 ################################

def _父目录(父网址:object)->str:
    '父网址对应的目录'
    文本=str(父网址 or '')
    if 文本.startswith('file:'):
        路径=文本[5:]
        if 路径.startswith('///'):
            路径=路径[3:]
        elif 路径.startswith('//'):
            路径=路径[2:]
        路径=路径.replace('/',os.sep)
    else:
        路径=os.path.abspath(文本)
    if os.path.isfile(路径):
        return os.path.dirname(路径)
    return 路径

def _找发行版目录(包名:str,父网址:object)->str|None:
    '从父目录向上找 site-packages，再按模块名反查提供它的发行版'
    当前=_父目录(父网址)
    while True:
        if os.path.isdir(当前):
            目录=模块所属发行版(包名,当前)
            if 目录 is not None:
                return 目录
        上一=os.path.dirname(当前)
        if 上一==当前:
            return None
        当前=上一

################################ 图标 ################################

def 读取图标文件(目标:str,标签:str)->str:
    '把本地图标文件收成 data URL'
    媒体=图标媒体类型.get(os.path.splitext(目标)[1].lower())
    if 媒体 is None:
        raise 启动错误(标签+'：图标必须是 SVG、PNG、JPEG 或 WebP')
    if not os.path.isfile(目标):
        raise 启动错误(标签+'：图标必须是普通文件')
    if os.path.getsize(目标)>最大图标字节:
        raise 启动错误(标签+': icon exceeds 256 KiB')
    文件对象=open(目标,'rb')
    try:
        字节=文件对象.read()
    finally:
        文件对象.close()
    if len(字节)>最大图标字节:
        raise 启动错误(标签+': icon exceeds 256 KiB')
    return 构造dataurl(媒体,字节)

def 图标属于(包目录:str)->str|None:
    '发行版目录下的 icon 文件。按扩展名顺序找第一个'
    for 拓展名 in 图标媒体类型:
        候选=os.path.join(包目录,'icon'+拓展名)
        if os.path.isfile(候选):
            return 读取图标文件(候选,候选)
    return None

################################ 文案 ################################

def 摘要文本(发行版:object)->str|None:
    'METADATA 的 Summary，非空才要'
    值=发行版.metadata['Summary']
    if isinstance(值,str) and 值.strip()!='':
        return 值.strip()
    return None

def 长描述(发行版:object)->str|None:
    'METADATA 正文，截到上限。空则没有'
    文本=发行版.metadata.get_payload() if hasattr(发行版.metadata,'get_payload') else None
    if not isinstance(文本,str) or 文本.strip()=='':
        return None
    编码=文本.encode('utf-8')
    if len(编码)>描述字节上限:
        文本=编码[:描述字节上限].decode('utf-8','ignore')+'…'
    return 文本

def 读取插件展示信息(说明符:str,父网址:object)->dict|None:
    '读发行版的展示文案与图标；子模块说明符不读'
    包名=裸包名(说明符)
    if 包名 is None or 包名!=说明符:
        return None
    try:
        目录=_找发行版目录(包名,父网址)
        if 目录 is None:
            return None
        发行版=元数据.PathDistribution(目录)
        文本={}
        标题=发行版.metadata['Name']
        if isinstance(标题,str) and 标题.strip()!='':
            文本['title']=标题.strip()
        摘要=摘要文本(发行版)
        if 摘要 is not None:
            文本['description']=摘要
        详情=长描述(发行版)
        if 详情 is not None:
            文本['detail']=详情
        #图标失败不丢掉已经读到的标题和描述。
        图标=None
        try:
            图标=图标属于(目录)
        except Exception as 错误:
            合并=dict(文本)
            合并['error']=f'插件元数据读取失败 {说明符}: {错误}'
            return 合并
        if len(文本)==0 and 图标 is None:
            return None
        结果=dict(文本)
        if 图标 is not None:
            结果['icon']=图标
        return 结果
    except Exception as 错误:
        return {'error':f'插件元数据读取失败 {说明符}: {错误}'}
